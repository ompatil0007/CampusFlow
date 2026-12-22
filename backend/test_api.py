import os
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

# Use an isolated temp SQLite DB for tests
_tmp_db = Path(tempfile.gettempdir()) / "campusflow_test.db"
if _tmp_db.exists():
    _tmp_db.unlink()
os.environ["CAMPUSFLOW_DB_PATH"] = str(_tmp_db)

from main import app  # noqa: E402


ROLES = [
    ("admin@campusflow.edu", "ROLE_SUPER_ADMIN"),
    ("principal@campusflow.edu", "ROLE_PRINCIPLE"),
    ("faculty@campusflow.edu", "ROLE_FACULTY"),
    ("student@campusflow.edu", "ROLE_STUDENT"),
    ("office@campusflow.edu", "ROLE_OFFICE"),
    ("librarian@campusflow.edu", "ROLE_LIB"),
    ("store@campusflow.edu", "ROLE_COOPERATIVE"),
    ("warden@campusflow.edu", "ROLE_WARDEN"),
]


def run_tests() -> None:
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200

        # 1. Login all 8 seeded roles
        tokens: dict[str, str] = {}
        for email, expected_role in ROLES:
            r = client.post("/auth/login", json={"email": email, "password": "Pass@123"})
            assert r.status_code == 200, r.text
            body = r.json()
            assert body["STS"] == "200", body
            assert body["CONTENT"]["userRole"] == expected_role
            tokens[expected_role] = f"Bearer {body['CONTENT']['token']}"

        admin_hdr = {"Authorization": tokens["ROLE_SUPER_ADMIN"]}
        student_hdr = {"Authorization": tokens["ROLE_STUDENT"]}

        # 2. Public metadata endpoints
        assert client.get("/department/").json()["STS"] == "200"
        assert client.get("/year/").json()["STS"] == "200"
        assert len(client.get("/batch/department/1").json()["CONTENT"]) >= 2

        # 3. Banners, Spreadsheets, Deadlines
        assert len(client.get("/banner/", headers=admin_hdr).json()["CONTENT"]) >= 2
        created_sheet = client.post(
            "/spreadsheet/create/1/3",
            headers=admin_hdr,
            json={"category": "NOTES", "description": "Test", "imageLink": "", "link": "https://example.com/n.pdf", "title": "Test Note"},
        ).json()
        assert created_sheet["STS"] == "200"
        sheet_id = created_sheet["CONTENT"]["id"]
        assert client.get("/spreadsheet/?category=NOTES&department=1", headers=student_hdr).json()["STS"] == "200"
        assert client.delete(f"/spreadsheet/delete/{sheet_id}", headers=admin_hdr).json()["STS"] == "200"
        assert client.get("/deadline/", headers=admin_hdr).json()["STS"] == "200"

        # 4. Library & Store/Stocks
        assert len(client.get("/books/", headers=student_hdr).json()["CONTENT"]) >= 2
        assert client.get("/store/status?category=LIB", headers=student_hdr).json()["CONTENT"] in ("true", "false")
        assert client.put("/store/toggle-status?category=LIB", headers=admin_hdr).json()["STS"] == "200"
        assert len(client.get("/stock/", headers=student_hdr).json()["CONTENT"]) >= 2

        # 5. Timetables, Reports, Admissions, Bonafide
        assert len(client.get("/timetable/category?category=REGULAR", headers=student_hdr).json()["CONTENT"]) >= 1
        assert len(client.get("/report/", headers=student_hdr).json()["CONTENT"]) >= 1
        assert len(client.get("/admission/", headers=admin_hdr).json()["CONTENT"]) >= 1
        assert len(client.get("/bonafide/", headers=admin_hdr).json()["CONTENT"]) >= 1

        # 6. OTP flow: OTP must never be returned; wrong OTP rejected
        otp_resp = client.post("/auth/send-otp?email=student@campusflow.edu").json()
        assert otp_resp["STS"] == "200" and otp_resp["CONTENT"] == "SENT"
        assert client.post("/auth/validate-otp?email=student@campusflow.edu&otp=000000").json()["STS"] != "200"
        assert client.put("/auth/changePassword?email=student@campusflow.edu&password=Hacked@123&otp=000000").json()["STS"] != "200"

        # 7. RBAC: student cannot do admin/staff writes or read admissions
        assert client.post("/department/create", headers=student_hdr, json={"name":"Hack","description":"x"}).status_code == 403
        assert client.delete("/banner/1", headers=student_hdr).status_code == 403
        assert client.get("/admission/", headers=student_hdr).status_code == 403
        assert client.post("/auth/super/register", json={"email":"evil@x.com","fullName":"E","password":"Pass@12345"}).status_code in (401,403)
        assert client.post("/student/create/1/1/1", json={"email":"evil2@x.com","enrollment":"1","fullName":"E","password":"Pass@12345"}).status_code in (401,403)
        assert client.get("/banner/").status_code == 401
        # ownership: student cannot read another student's bonafide
        assert client.get("/bonafide/student/999", headers=student_hdr).status_code == 403

        # 8. Structured academic + agent
        assert client.get("/academic/attendance/me", headers=student_hdr).json()["STS"] == "200"
        assert client.get("/academic/today", headers=student_hdr).json()["STS"] == "200"
        agent = client.post("/agent/query", headers=student_hdr, json={"query":"my attendance"}).json()
        assert agent["CONTENT"]["intent"] == "attendance" and agent["CONTENT"]["grounded"]
        assert client.get("/agent/morning-brief", headers=student_hdr).json()["STS"] == "200"

        # 9. Intelligent home UX: one role-aware call
        home = client.get("/ux/home", headers=student_hdr).json()
        assert home["STS"] == "200", home
        hc = home["CONTENT"]
        assert hc["greeting"] and hc["role"] == "ROLE_STUDENT" and "agent" in hc["quickActions"]
        assert isinstance(hc["insights"], list) and hc["insights"]
        assert set(hc["storesOpen"]) == {"LIB", "GODOWN", "HOSTEL"}
        assert client.get("/ux/home").status_code == 401

    if _tmp_db.exists():
        _tmp_db.unlink()
    print("ALL_TESTS_PASSED")


if __name__ == "__main__":
    run_tests()
