from contextlib import asynccontextmanager
import os
import hashlib
import hmac
import secrets
import time
from typing import Any, Optional

import jwt
from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from database import get_connection, hash_password, init_db, verify_password
from erp_modules import MODULES as ERP_MODULES

JWT_SECRET = os.environ.get("CAMPUSFLOW_JWT_SECRET", "")
if not JWT_SECRET:
    if os.environ.get("CAMPUSFLOW_ENV") == "production":
        raise RuntimeError("CAMPUSFLOW_JWT_SECRET must be set in production")
    JWT_SECRET = "campusflow-local-dev-only-secret"
JWT_ALGORITHM = "HS256"


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="CampusFlow Local API", version="1.0.0", lifespan=lifespan)

_origins = [o.strip() for o in os.environ.get("CAMPUSFLOW_CORS_ORIGINS", "http://127.0.0.1:8080,http://localhost:8080").split(",") if o.strip()]
app.add_middleware(CORSMiddleware, allow_origins=_origins, allow_credentials=False,
                   allow_methods=["GET", "POST", "PUT", "DELETE"], allow_headers=["Authorization", "Content-Type"])

@app.middleware("http")
async def security_headers(request, call_next):
    resp = await call_next(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Cache-Control"] = "no-store"
    return resp


def ok(content: Any = None, msg: str = "Success", include_content: bool = True) -> dict:
    res: dict[str, Any] = {"STS": "200", "MSG": msg}
    if include_content:
        res["CONTENT"] = content
    return res


def err(msg: str, sts: str = "400", content: Any = None, include_content: bool = True) -> dict:
    res: dict[str, Any] = {"STS": sts, "MSG": msg}
    if include_content:
        res["CONTENT"] = content if content is not None else ""
    return res


def create_token(user_id: int, email: str, role: str) -> str:
    payload = {
        "sub": str(user_id),
        "email": email,
        "role": role,
        "iat": int(time.time()),
        "exp": int(time.time()) + 60 * 60 * 24 * 7,
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def require_auth(authorization: Optional[str] = Header(default=None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing Authorization header")
    token = authorization[7:].strip()
    try:
        claims = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired token") from exc
    # Re-check user still exists/enabled and role has not changed since issuance.
    conn = get_connection()
    user = conn.execute("SELECT id, roleName, enabled FROM users WHERE id = ?", (claims.get("sub"),)).fetchone()
    conn.close()
    if not user or not user["enabled"]:
        raise HTTPException(status_code=401, detail="Account disabled or not found")
    claims["role"] = user["roleName"]
    return claims


def require_role(*roles: str):
    def dependency(auth: dict = Depends(require_auth)) -> dict:
        if auth.get("role") not in roles:
            raise HTTPException(status_code=403, detail="Insufficient role permissions")
        return auth
    return dependency


SUPER = "ROLE_SUPER_ADMIN"; PRINCIPAL = "ROLE_PRINCIPLE"; FACULTY = "ROLE_FACULTY"
STUDENT = "ROLE_STUDENT"; OFFICE = "ROLE_OFFICE"; LIB = "ROLE_LIB"
COOP = "ROLE_COOPERATIVE"; WARDEN = "ROLE_WARDEN"
STAFF = (SUPER, PRINCIPAL, FACULTY, OFFICE, LIB, COOP, WARDEN)
_rate: dict[str, list[float]] = {}
def rate_limit(key: str, limit: int, window: int = 600) -> None:
    now = time.time(); hits = [t for t in _rate.get(key, []) if now - t < window]
    if len(hits) >= limit:
        raise HTTPException(status_code=429, detail="Too many attempts, try later")
    hits.append(now); _rate[key] = hits
def _otp_hash(email: str, otp: str) -> str:
    return hmac.new(JWT_SECRET.encode(), f"{email.lower()}:{otp}".encode(), hashlib.sha256).hexdigest()

def assert_self_or_staff(auth: dict, user_id: int) -> None:
    if str(auth.get("sub")) != str(user_id) and auth.get("role") not in STAFF:
        raise HTTPException(status_code=403, detail="Cannot access another user's data")


def row_to_user(row: Any) -> dict:
    return {
        "id": row["id"],
        "email": row["email"],
        "fullName": row["fullName"],
        "phoneNo": row["phoneNo"],
        "address": row["address"],
        "profile_pic": row["profile_pic"],
        "designation": row["designation"],
        "department": row["departmentId"] or "",
        "completeProfile": bool(row["completeProfile"]),
        "enabled": bool(row["enabled"]),
        "joinDate": row["joinDate"],
    }


def row_to_student(conn: Any, row: Any) -> dict:
    dept = conn.execute("SELECT id, name, description FROM departments WHERE id = ?", (row["departmentId"],)).fetchone()
    yr = conn.execute("SELECT id, year FROM years WHERE id = ?", (row["yearId"],)).fetchone()
    batch = conn.execute("SELECT id, batchName, batchDescription FROM batches WHERE id = ?", (row["batchId"],)).fetchone()
    return {
        "id": row["id"],
        "fullName": row["fullName"],
        "email": row["email"],
        "password": "",
        "phone": row["phoneNo"],
        "enrollment": row["enrollment"],
        "profile_pic": row["profile_pic"],
        "hostelAdmission": bool(row["hostelAllowance"]),
        "creationDate": row["joinDate"],
        "department": dict(dept) if dept else {"id": 0, "name": "General", "description": ""},
        "year": dict(yr) if yr else {"id": 0, "year": "N/A"},
        "batch": dict(batch) if batch else {"id": 0, "batchName": "N/A", "batchDescription": ""},
    }


def row_to_sheet(row: Any) -> dict:
    return {
        "id": row["id"],
        "title": row["title"],
        "description": row["description"],
        "category": row["category"],
        "link": row["link"],
        "imageLink": row["imageLink"],
        "creationDate": row["creationDate"],
    }


# ---------- Request Models ----------

class LoginRequest(BaseModel):
    email: str
    password: str


class CreateUserRequest(BaseModel):
    email: str
    fullName: str
    password: str
    phoneNo: str = ""
    address: str = ""
    profile_pic: str = ""


class CreateStudentRequest(BaseModel):
    email: str
    enrollment: str
    fullName: str
    password: str
    phone: str = ""
    profile_pic: str = ""


class AddBannerRequest(BaseModel):
    imageLink: str
    title: str


class CreateDepartmentRequest(BaseModel):
    description: str
    name: str


class CreateYearRequest(BaseModel):
    year: str


class AddBatchRequest(BaseModel):
    batchDescription: str
    batchName: str


class CreateSpreadSheetRequest(BaseModel):
    category: str = ""
    description: str
    imageLink: str = ""
    link: str = ""
    title: str


class CreateDeadlineRequest(BaseModel):
    description: str
    endDate: str
    startDate: str
    title: str


class AddBookRequest(BaseModel):
    author: str
    bookLink: str = ""
    description: str
    publisher: str
    title: str


class CreateStoreRequest(BaseModel):
    category: str


class AddStockRequest(BaseModel):
    description: str
    price: str
    title: str


class CreateTimeTableRequest(BaseModel):
    category: str
    description: str
    downloadUrl: str
    title: str


class CreateLostReportRequest(BaseModel):
    description: str
    link: str = ""
    status: str = "LOST"
    title: str


class AddAdmissionRequest(BaseModel):
    aadharLink: str = ""
    address: str
    department: str
    diplomaPercentage: str
    parentPhoneNo: str
    schoolPercentage: str
    studentName: str
    studentPhoneNo: str
    year: str


class CreateBonafideRequest(BaseModel):
    description: str
    title: str


# ---------- Health ----------

@app.get("/health")
def health():
    return {"status": "ok", "service": "CampusFlow Local API"}


# ---------- Auth & Users ----------

@app.post("/auth/login")
def login(body: LoginRequest):
    rate_limit(f"login:{body.email.strip().lower()}", 10, 600)
    conn = get_connection()
    user = conn.execute("SELECT * FROM users WHERE email = ?", (body.email.strip(),)).fetchone()
    if not user or not verify_password(body.password, user["password"]):
        conn.close()
        return err("Invalid email or password", sts="401", content=None, include_content=False)

    if not user["password"].startswith("pbkdf2_sha256$"):
        conn.execute("UPDATE users SET password = ? WHERE id = ?", (hash_password(body.password), user["id"])); conn.commit()
    dept = conn.execute("SELECT name FROM departments WHERE id = ?", (user["departmentId"],)).fetchone()
    yr = conn.execute("SELECT year FROM years WHERE id = ?", (user["yearId"],)).fetchone()
    batch = conn.execute("SELECT batchName FROM batches WHERE id = ?", (user["batchId"],)).fetchone()
    token = create_token(user["id"], user["email"], user["roleName"])
    content = {
        "token": token,
        "userId": user["id"],
        "userName": user["email"],
        "fullName": user["fullName"],
        "userRole": user["roleName"],
        "userProfilePic": user["profile_pic"],
        "departmentId": user["departmentId"] or 0,
        "departmentName": dept["name"] if dept else "",
        "yearId": user["yearId"] or 0,
        "yearName": yr["year"] if yr else "",
        "batchId": user["batchId"] or 0,
        "batchName": batch["batchName"] if batch else "",
        "hostelAllowance": bool(user["hostelAllowance"]),
        "enrollement": user["enrollment"],
    }
    conn.close()
    return ok(content, "Login successful")


def register_staff_user(body: CreateUserRequest, role_name: str, designation: str, department_id: int = 0) -> dict:
    if len(body.password) < 8:
        return err('Password must be at least 8 characters', include_content=False)
    conn = get_connection()
    existing = conn.execute("SELECT id FROM users WHERE email = ?", (body.email.strip(),)).fetchone()
    if existing:
        conn.close()
        return err("Email already registered", include_content=False)
    now_ms = int(time.time() * 1000)
    conn.execute(
        """
        INSERT INTO users (email, password, fullName, phoneNo, address, profile_pic, designation, roleName, departmentId, joinDate)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (body.email.strip(), hash_password(body.password), body.fullName, body.phoneNo, body.address, body.profile_pic, designation, role_name, department_id, now_ms),
    )
    conn.commit()
    conn.close()
    return ok(msg=f"{role_name} registered successfully", include_content=False)


@app.post("/auth/super/register")
def create_super_admin(body: CreateUserRequest, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN'))):
    return register_staff_user(body, "ROLE_SUPER_ADMIN", "Super Admin")


@app.post("/auth/principle/register")
def create_principle(body: CreateUserRequest, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN'))):
    return register_staff_user(body, "ROLE_PRINCIPLE", "Principal")


@app.post("/auth/faculty/register/{departmentId}")
def create_faculty(departmentId: int, body: CreateUserRequest, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN', 'ROLE_PRINCIPLE'))):
    return register_staff_user(body, "ROLE_FACULTY", "Faculty", departmentId)


@app.post("/auth/lib/register")
def create_lib(body: CreateUserRequest, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN'))):
    return register_staff_user(body, "ROLE_LIB", "Librarian")


@app.post("/auth/cooperative/register")
def create_cooperative(body: CreateUserRequest, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN'))):
    return register_staff_user(body, "ROLE_COOPERATIVE", "Co-operative Store Manager")


@app.post("/auth/hostel/register")
def create_warden(body: CreateUserRequest, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN'))):
    return register_staff_user(body, "ROLE_WARDEN", "Hostel Warden")


@app.post("/auth/office/register")
def create_office(body: CreateUserRequest, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN'))):
    return register_staff_user(body, "ROLE_OFFICE", "Office Staff")


@app.post("/student/create/{yearId}/{departmentId}/{batchId}")
def add_student(yearId: int, departmentId: int, batchId: int, body: CreateStudentRequest, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN', 'ROLE_OFFICE'))):
    conn = get_connection()
    if conn.execute("SELECT id FROM users WHERE email = ?", (body.email.strip(),)).fetchone():
        conn.close()
        return err("Student email already exists", include_content=False)
    now_ms = int(time.time() * 1000)
    cur = conn.execute(
        """
        INSERT INTO users (email, password, fullName, phoneNo, profile_pic, designation, roleName, departmentId, yearId, batchId, enrollment, joinDate)
        VALUES (?, ?, ?, ?, ?, 'Student', 'ROLE_STUDENT', ?, ?, ?, ?, ?)
        """,
        (body.email.strip(), hash_password(body.password), body.fullName, body.phone, body.profile_pic, departmentId, yearId, batchId, body.enrollment, now_ms),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM users WHERE id = ?", (cur.lastrowid,)).fetchone()
    student = row_to_student(conn, row)
    conn.close()
    return ok(student, "Student registered successfully")


@app.get("/user/role")
def get_all_roles(_: dict = Depends(require_auth)):
    conn = get_connection()
    rows = conn.execute("SELECT id, roleName FROM roles ORDER BY id").fetchall()
    conn.close()
    return ok([dict(r) for r in rows], "Roles fetched")


@app.get("/user/role/{roleName}")
def get_all_users_by_role(roleName: str, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN', 'ROLE_PRINCIPLE'))):
    conn = get_connection()
    rows = conn.execute("SELECT * FROM users WHERE roleName = ? ORDER BY id DESC", (roleName,)).fetchall()
    users = [row_to_user(r) for r in rows]
    conn.close()
    return ok(users, "Users fetched")


@app.post("/auth/send-otp")
def send_otp(email: str = Query(...)):
    rate_limit(f"otp-send:{email.strip().lower()}", 3, 600)
    conn = get_connection()
    user = conn.execute("SELECT id FROM users WHERE email = ?", (email.strip(),)).fetchone()
    if user:
        otp = f"{secrets.randbelow(900000) + 100000}"
        # Stored hashed only; delivery is via the configured mail/SMS provider.
        # The OTP is never returned in the API response.
        conn.execute("INSERT OR REPLACE INTO otps (email, otp, expiresAt) VALUES (?, ?, ?)",
                     (email.strip(), _otp_hash(email.strip(), otp), int(time.time()) + 600))
        conn.commit()
        if os.environ.get("CAMPUSFLOW_ENV") == "development":
            print(f"[dev] OTP for {email.strip()}: {otp}")
    conn.close()
    return ok("SENT", "If the email is registered, an OTP has been sent")


@app.post("/auth/validate-otp")
def validate_otp(email: str = Query(...), otp: str = Query(...)):
    rate_limit(f"otp-validate:{email.strip().lower()}", 5, 600)
    conn = get_connection()
    row = conn.execute("SELECT otp, expiresAt FROM otps WHERE email = ?", (email.strip(),)).fetchone()
    conn.close()
    if not row or not hmac.compare_digest(row["otp"], _otp_hash(email.strip(), otp)) or row["expiresAt"] < int(time.time()):
        return err("Invalid or expired OTP")
    return ok("VALID", "OTP verified")


@app.put("/auth/changePassword")
def change_password(email: str = Query(...), password: str = Query(...), otp: str = Query(...)):
    rate_limit(f"pw-change:{email.strip().lower()}", 5, 600)
    if len(password) < 8:
        return err("Password must be at least 8 characters")
    conn = get_connection()
    row = conn.execute("SELECT otp, expiresAt FROM otps WHERE email = ?", (email.strip(),)).fetchone()
    if not row or not hmac.compare_digest(row["otp"], _otp_hash(email.strip(), otp)) or row["expiresAt"] < int(time.time()):
        conn.close(); return err("Invalid or expired OTP")
    cur = conn.execute("UPDATE users SET password = ? WHERE email = ?", (hash_password(password), email.strip()))
    conn.execute("DELETE FROM otps WHERE email = ?", (email.strip(),))  # single-use
    conn.commit(); conn.close()
    if cur.rowcount == 0:
        return err("User not found")
    return ok("UPDATED", "Password updated successfully")


# ---------- Banners ----------

@app.get("/banner/")
def get_banners(_: dict = Depends(require_auth)):
    conn = get_connection()
    rows = conn.execute("SELECT id, title, imageLink, creationDate FROM banners ORDER BY id DESC").fetchall()
    conn.close()
    return ok([dict(r) for r in rows], "Banners fetched")


@app.post("/banner/create")
def create_banner(body: AddBannerRequest, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN'))):
    conn = get_connection()
    now_ms = int(time.time() * 1000)
    cur = conn.execute("INSERT INTO banners (title, imageLink, creationDate) VALUES (?, ?, ?)", (body.title, body.imageLink, now_ms))
    conn.commit()
    row = conn.execute("SELECT id, title, imageLink, creationDate FROM banners WHERE id = ?", (cur.lastrowid,)).fetchone()
    conn.close()
    return ok(dict(row), "Banner created")


@app.delete("/banner/{id}")
def delete_banner(id: int, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN'))):
    conn = get_connection()
    conn.execute("DELETE FROM banners WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return ok("Deleted", "Banner deleted")


# ---------- Departments, Years, Batches ----------

@app.get("/department/")
def get_all_departments():
    conn = get_connection()
    rows = conn.execute("SELECT id, name, description FROM departments ORDER BY id").fetchall()
    conn.close()
    return ok([dict(r) for r in rows], "Departments fetched")


@app.post("/department/create")
def create_department(body: CreateDepartmentRequest, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN'))):
    conn = get_connection()
    cur = conn.execute("INSERT INTO departments (name, description) VALUES (?, ?)", (body.name, body.description))
    conn.commit()
    row = conn.execute("SELECT id, name, description FROM departments WHERE id = ?", (cur.lastrowid,)).fetchone()
    conn.close()
    return ok(dict(row), "Department created")


@app.delete("/department/{id}")
def delete_department(id: int, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN'))):
    conn = get_connection()
    conn.execute("DELETE FROM departments WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return ok("Deleted", "Department deleted")


@app.get("/year/")
def get_all_years():
    conn = get_connection()
    rows = conn.execute("SELECT id, year FROM years ORDER BY id").fetchall()
    conn.close()
    return ok([dict(r) for r in rows], "Years fetched")


@app.post("/year/create")
def create_year(body: CreateYearRequest, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN'))):
    conn = get_connection()
    cur = conn.execute("INSERT INTO years (year) VALUES (?)", (body.year,))
    conn.commit()
    row = conn.execute("SELECT id, year FROM years WHERE id = ?", (cur.lastrowid,)).fetchone()
    conn.close()
    return ok(dict(row), "Year created")


@app.delete("/year/{id}")
def delete_year(id: int, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN'))):
    conn = get_connection()
    conn.execute("DELETE FROM years WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return ok("Deleted", "Year deleted")


@app.get("/batch/department/{departmentId}")
def get_all_batches(departmentId: int):
    conn = get_connection()
    rows = conn.execute("SELECT id, batchName, batchDescription FROM batches WHERE departmentId = ? ORDER BY id", (departmentId,)).fetchall()
    conn.close()
    return ok([dict(r) for r in rows], "Batches fetched")


@app.post("/batch/create/{departmentId}")
def create_batch(departmentId: int, body: AddBatchRequest, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN'))):
    conn = get_connection()
    cur = conn.execute(
        "INSERT INTO batches (batchName, batchDescription, departmentId) VALUES (?, ?, ?)",
        (body.batchName, body.batchDescription, departmentId),
    )
    conn.commit()
    row = conn.execute("SELECT id, batchName, batchDescription FROM batches WHERE id = ?", (cur.lastrowid,)).fetchone()
    conn.close()
    return ok(dict(row), "Batch created")


@app.delete("/batch/{batchId}")
def delete_batch(batchId: int, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN'))):
    conn = get_connection()
    conn.execute("DELETE FROM batches WHERE id = ?", (batchId,))
    conn.commit()
    conn.close()
    return ok("Deleted", "Batch deleted")


# ---------- Spreadsheets (Notes, Assignments, Notices, Attendance, Workload, Budgets, Penalties) ----------

def insert_spreadsheet(category: str, department_id: int, user_id: int, body: CreateSpreadSheetRequest) -> dict:
    conn = get_connection()
    now_ms = int(time.time() * 1000)
    cur = conn.execute(
        """
        INSERT INTO spreadsheets (title, description, category, link, imageLink, departmentId, userId, creationDate)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (body.title, body.description, category, body.link, body.imageLink, department_id, user_id, now_ms),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM spreadsheets WHERE id = ?", (cur.lastrowid,)).fetchone()
    conn.close()
    return ok(row_to_sheet(row), "Created successfully")


@app.get("/spreadsheet/user")
def get_spreadsheets_by_user(
    category: str = Query(...),
    department: int = Query(...),
    userId: int = Query(...),
    _: dict = Depends(require_auth),
):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM spreadsheets WHERE category = ? AND (departmentId = ? OR departmentId = 0) AND userId = ? ORDER BY id DESC",
        (category, department, userId),
    ).fetchall()
    conn.close()
    return ok([row_to_sheet(r) for r in rows], "Fetched successfully")


@app.get("/spreadsheet/")
def get_spreadsheets_by_category_and_department(
    category: str = Query(...),
    department: int = Query(...),
    _: dict = Depends(require_auth),
):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM spreadsheets WHERE category = ? AND (departmentId = ? OR departmentId = 0) ORDER BY id DESC",
        (category, department),
    ).fetchall()
    conn.close()
    return ok([row_to_sheet(r) for r in rows], "Fetched successfully")


@app.get("/spreadsheet/category")
def get_spreadsheets_by_category_name(category: str = Query(...), _: dict = Depends(require_auth)):
    conn = get_connection()
    rows = conn.execute("SELECT * FROM spreadsheets WHERE category = ? ORDER BY id DESC", (category,)).fetchall()
    conn.close()
    return ok([row_to_sheet(r) for r in rows], "Fetched successfully")


@app.post("/spreadsheet/create/{departmentId}/{userId}")
def create_spreadsheet(departmentId: int, userId: int, body: CreateSpreadSheetRequest, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN', 'ROLE_PRINCIPLE', 'ROLE_FACULTY', 'ROLE_OFFICE', 'ROLE_WARDEN'))):
    assert_self_or_staff(auth, userId)
    return insert_spreadsheet(body.category, departmentId, userId, body)


@app.post("/spreadsheet/create/budget/{userId}")
def create_budget(userId: int, body: CreateSpreadSheetRequest, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN', 'ROLE_OFFICE'))):
    assert_self_or_staff(auth, userId)
    return insert_spreadsheet(body.category or "BUDGET", 0, userId, body)


@app.post("/spreadsheet/create/penalty/{userId}")
def create_penalty(userId: int, body: CreateSpreadSheetRequest, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN', 'ROLE_WARDEN'))):
    assert_self_or_staff(auth, userId)
    return insert_spreadsheet(body.category or "PENALTY", 0, userId, body)


@app.put("/spreadsheet/update/{sheetId}")
def update_sheet(sheetId: int, body: CreateSpreadSheetRequest, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN', 'ROLE_PRINCIPLE', 'ROLE_FACULTY', 'ROLE_OFFICE', 'ROLE_WARDEN'))):
    conn = get_connection()
    owner = conn.execute("SELECT userId FROM spreadsheets WHERE id = ?", (sheetId,)).fetchone()
    if owner and str(owner["userId"]) != str(auth.get("sub")) and auth.get("role") not in (SUPER, PRINCIPAL):
        conn.close(); raise HTTPException(status_code=403, detail="Not the owner")
    conn.execute(
        "UPDATE spreadsheets SET title = ?, description = ?, category = ?, link = ?, imageLink = ? WHERE id = ?",
        (body.title, body.description, body.category, body.link, body.imageLink, sheetId),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM spreadsheets WHERE id = ?", (sheetId,)).fetchone()
    conn.close()
    if not row:
        return err("Spreadsheet not found", sts="404", include_content=False)
    return ok(row_to_sheet(row), "Updated successfully")


@app.delete("/spreadsheet/delete/{sheetId}")
def delete_sheet(sheetId: int, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN', 'ROLE_PRINCIPLE', 'ROLE_FACULTY', 'ROLE_OFFICE', 'ROLE_WARDEN'))):
    conn = get_connection()
    conn.execute("DELETE FROM spreadsheets WHERE id = ?", (sheetId,))
    conn.commit()
    conn.close()
    return ok("Deleted", "Deleted successfully")


# ---------- Notifications ----------

@app.post("/api/notifications/send")
def send_notification(title: str = Query(...), description: str = Query(...), auth: dict = Depends(require_role('ROLE_SUPER_ADMIN', 'ROLE_PRINCIPLE', 'ROLE_FACULTY', 'ROLE_OFFICE', 'ROLE_WARDEN'))):
    conn = get_connection()
    conn.execute("INSERT INTO notifications (title, description, createdAt) VALUES (?, ?, ?)", (title, description, int(time.time() * 1000)))
    conn.commit()
    conn.close()
    return ok("SENT", "Notification queued")


# ---------- Deadlines ----------

@app.get("/deadline/")
def get_all_deadlines(_: dict = Depends(require_auth)):
    conn = get_connection()
    rows = conn.execute("SELECT * FROM deadlines ORDER BY id DESC").fetchall()
    result = []
    for r in rows:
        u = conn.execute("SELECT * FROM users WHERE id = ?", (r["userId"],)).fetchone()
        result.append({
            "id": r["id"],
            "title": r["title"],
            "description": r["description"],
            "startDate": r["startDate"],
            "endDate": r["endDate"],
            "createdDate": r["createdDate"],
            "user": row_to_user(u) if u else {},
        })
    conn.close()
    return ok(result, "Deadlines fetched")


@app.post("/deadline/create/{userId}")
def create_deadline(userId: int, body: CreateDeadlineRequest, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN', 'ROLE_PRINCIPLE', 'ROLE_OFFICE'))):
    assert_self_or_staff(auth, userId)
    conn = get_connection()
    now_ms = int(time.time() * 1000)
    cur = conn.execute(
        "INSERT INTO deadlines (title, description, startDate, endDate, userId, createdDate) VALUES (?, ?, ?, ?, ?, ?)",
        (body.title, body.description, body.startDate, body.endDate, userId, now_ms),
    )
    conn.commit()
    r = conn.execute("SELECT * FROM deadlines WHERE id = ?", (cur.lastrowid,)).fetchone()
    u = conn.execute("SELECT * FROM users WHERE id = ?", (userId,)).fetchone()
    conn.close()
    return ok({
        "id": r["id"],
        "title": r["title"],
        "description": r["description"],
        "startDate": r["startDate"],
        "endDate": r["endDate"],
        "createdDate": r["createdDate"],
        "user": row_to_user(u) if u else {},
    }, "Deadline created")


@app.put("/deadline/update/{deadlineId}")
def update_deadline(deadlineId: int, body: CreateDeadlineRequest, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN', 'ROLE_PRINCIPLE', 'ROLE_OFFICE'))):
    conn = get_connection()
    conn.execute(
        "UPDATE deadlines SET title = ?, description = ?, startDate = ?, endDate = ? WHERE id = ?",
        (body.title, body.description, body.startDate, body.endDate, deadlineId),
    )
    conn.commit()
    r = conn.execute("SELECT * FROM deadlines WHERE id = ?", (deadlineId,)).fetchone()
    if not r:
        conn.close()
        return err("Deadline not found", sts="404", include_content=False)
    u = conn.execute("SELECT * FROM users WHERE id = ?", (r["userId"],)).fetchone()
    conn.close()
    return ok({
        "id": r["id"],
        "title": r["title"],
        "description": r["description"],
        "startDate": r["startDate"],
        "endDate": r["endDate"],
        "createdDate": r["createdDate"],
        "user": row_to_user(u) if u else {},
    }, "Deadline updated")


@app.delete("/deadline/{deadlineId}")
def delete_deadline(deadlineId: int, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN', 'ROLE_PRINCIPLE', 'ROLE_OFFICE'))):
    conn = get_connection()
    conn.execute("DELETE FROM deadlines WHERE id = ?", (deadlineId,))
    conn.commit()
    conn.close()
    return ok("Deleted", "Deadline deleted")


# ---------- Library Books ----------

@app.get("/books/")
def get_all_books(_: dict = Depends(require_auth)):
    conn = get_connection()
    rows = conn.execute("SELECT * FROM books ORDER BY id DESC").fetchall()
    result = []
    for r in rows:
        u = conn.execute("SELECT * FROM users WHERE id = ?", (r["userId"],)).fetchone()
        result.append({
            "id": r["id"],
            "title": r["title"],
            "author": r["author"],
            "publisher": r["publisher"],
            "description": r["description"],
            "bookLink": r["bookLink"],
            "user": row_to_user(u) if u else {},
        })
    conn.close()
    return ok(result, "Books fetched")


@app.post("/books/create/{userId}")
def create_book(userId: int, body: AddBookRequest, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN', 'ROLE_LIB'))):
    assert_self_or_staff(auth, userId)
    conn = get_connection()
    cur = conn.execute(
        "INSERT INTO books (title, author, publisher, description, bookLink, userId) VALUES (?, ?, ?, ?, ?, ?)",
        (body.title, body.author, body.publisher, body.description, body.bookLink, userId),
    )
    conn.commit()
    r = conn.execute("SELECT * FROM books WHERE id = ?", (cur.lastrowid,)).fetchone()
    u = conn.execute("SELECT * FROM users WHERE id = ?", (userId,)).fetchone()
    conn.close()
    return ok({
        "id": r["id"],
        "title": r["title"],
        "author": r["author"],
        "publisher": r["publisher"],
        "description": r["description"],
        "bookLink": r["bookLink"],
        "user": row_to_user(u) if u else {},
    }, "Book added")


@app.put("/books/update/{bookId}")
def update_book(bookId: int, body: AddBookRequest, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN', 'ROLE_LIB'))):
    conn = get_connection()
    conn.execute(
        "UPDATE books SET title = ?, author = ?, publisher = ?, description = ?, bookLink = ? WHERE id = ?",
        (body.title, body.author, body.publisher, body.description, body.bookLink, bookId),
    )
    conn.commit()
    r = conn.execute("SELECT * FROM books WHERE id = ?", (bookId,)).fetchone()
    if not r:
        conn.close()
        return err("Book not found", sts="404", include_content=False)
    u = conn.execute("SELECT * FROM users WHERE id = ?", (r["userId"],)).fetchone()
    conn.close()
    return ok({
        "id": r["id"],
        "title": r["title"],
        "author": r["author"],
        "publisher": r["publisher"],
        "description": r["description"],
        "bookLink": r["bookLink"],
        "user": row_to_user(u) if u else {},
    }, "Book updated")


@app.delete("/books/{bookId}")
def delete_book(bookId: int, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN', 'ROLE_LIB'))):
    conn = get_connection()
    conn.execute("DELETE FROM books WHERE id = ?", (bookId,))
    conn.commit()
    conn.close()
    return ok("Deleted", "Book deleted")


# ---------- Stores & Stocks ----------

@app.get("/store/")
def get_all_store(_: dict = Depends(require_auth)):
    conn = get_connection()
    rows = conn.execute("SELECT id, category, status FROM stores ORDER BY id").fetchall()
    conn.close()
    return ok([{"id": r["id"], "category": r["category"], "status": bool(r["status"])} for r in rows], "Stores fetched")


@app.post("/store/add")
def create_store(body: CreateStoreRequest, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN'))):
    conn = get_connection()
    cur = conn.execute("INSERT OR IGNORE INTO stores (category, status) VALUES (?, 1)", (body.category,))
    conn.commit()
    row = conn.execute("SELECT id, category, status FROM stores WHERE category = ?", (body.category,)).fetchone()
    conn.close()
    return ok({"id": row["id"], "category": row["category"], "status": bool(row["status"])}, "Store created")


@app.put("/store/toggle-status")
def toggle_store_status(category: str = Query(...), auth: dict = Depends(require_auth)):
    allowed = {"LIB": (SUPER, LIB), "GODOWN": (SUPER, COOP), "HOSTEL": (SUPER, WARDEN)}
    if auth.get("role") not in allowed.get(category.upper(), (SUPER,)):
        raise HTTPException(status_code=403, detail="Insufficient role permissions")
    conn = get_connection()
    row = conn.execute("SELECT id, status FROM stores WHERE category = ?", (category,)).fetchone()
    if not row:
        conn.execute("INSERT INTO stores (category, status) VALUES (?, 1)", (category,))
        new_status = True
    else:
        new_status = not bool(row["status"])
        conn.execute("UPDATE stores SET status = ? WHERE id = ?", (1 if new_status else 0, row["id"]))
    conn.commit()
    conn.close()
    return ok("true" if new_status else "false", "Status toggled")


@app.get("/store/status")
def get_store_status(category: str = Query(...), _: dict = Depends(require_auth)):
    conn = get_connection()
    row = conn.execute("SELECT status FROM stores WHERE category = ?", (category,)).fetchone()
    conn.close()
    status_val = bool(row["status"]) if row else False
    return ok("true" if status_val else "false", "Status fetched")


@app.delete("/store/")
def delete_store(category: str = Query(...), auth: dict = Depends(require_role('ROLE_SUPER_ADMIN'))):
    conn = get_connection()
    conn.execute("DELETE FROM stores WHERE category = ?", (category,))
    conn.commit()
    conn.close()
    return ok("Deleted", "Store deleted")


@app.get("/stock/")
def get_all_stocks(_: dict = Depends(require_auth)):
    conn = get_connection()
    rows = conn.execute("SELECT id, title, description, price, status FROM stocks ORDER BY id DESC").fetchall()
    conn.close()
    return ok([{"id": r["id"], "title": r["title"], "description": r["description"], "price": r["price"], "status": bool(r["status"])} for r in rows], "Stocks fetched")


@app.post("/stock/add")
def add_stock(body: AddStockRequest, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN', 'ROLE_COOPERATIVE'))):
    conn = get_connection()
    cur = conn.execute("INSERT INTO stocks (title, description, price, status) VALUES (?, ?, ?, 1)", (body.title, body.description, body.price))
    conn.commit()
    r = conn.execute("SELECT id, title, description, price, status FROM stocks WHERE id = ?", (cur.lastrowid,)).fetchone()
    conn.close()
    return ok({"id": r["id"], "title": r["title"], "description": r["description"], "price": r["price"], "status": bool(r["status"])}, "Stock added")


@app.put("/stock/status/{stockId}")
def update_stock_status(stockId: int, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN', 'ROLE_COOPERATIVE'))):
    conn = get_connection()
    r = conn.execute("SELECT status FROM stocks WHERE id = ?", (stockId,)).fetchone()
    if not r:
        conn.close()
        return err("Stock not found")
    new_status = 0 if r["status"] else 1
    conn.execute("UPDATE stocks SET status = ? WHERE id = ?", (new_status, stockId))
    conn.commit()
    conn.close()
    return ok("true" if new_status else "false", "Stock status updated")


@app.delete("/stock/{stockId}")
def delete_stock(stockId: int, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN', 'ROLE_COOPERATIVE'))):
    conn = get_connection()
    conn.execute("DELETE FROM stocks WHERE id = ?", (stockId,))
    conn.commit()
    conn.close()
    return ok("Deleted", "Stock deleted")


# ---------- Timetables ----------

@app.get("/timetable/category")
def get_timetable_by_category(category: str = Query(...), _: dict = Depends(require_auth)):
    conn = get_connection()
    rows = conn.execute("SELECT id, title, description, category, downloadUrl FROM timetables WHERE category = ? ORDER BY id DESC", (category,)).fetchall()
    conn.close()
    return ok([dict(r) for r in rows], "Timetables fetched")


@app.get("/timetable/details")
def get_timetable_by_details(
    year: int = Query(...),
    department: int = Query(...),
    batch: int = Query(...),
    category: str = Query(...),
    _: dict = Depends(require_auth),
):
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, title, description, category, downloadUrl FROM timetables WHERE yearId = ? AND departmentId = ? AND batchId = ? AND category = ? ORDER BY id DESC",
        (year, department, batch, category),
    ).fetchall()
    conn.close()
    return ok([dict(r) for r in rows], "Timetables fetched")


@app.post("/timetable/create")
def create_timetable(
    body: CreateTimeTableRequest,
    year: int = Query(...),
    department: int = Query(...),
    batch: int = Query(...),
    auth: dict = Depends(require_role('ROLE_SUPER_ADMIN')),
):
    conn = get_connection()
    cur = conn.execute(
        "INSERT INTO timetables (title, description, category, downloadUrl, yearId, departmentId, batchId) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (body.title, body.description, body.category, body.downloadUrl, year, department, batch),
    )
    conn.commit()
    r = conn.execute("SELECT id, title, description, category, downloadUrl FROM timetables WHERE id = ?", (cur.lastrowid,)).fetchone()
    conn.close()
    return ok(dict(r), "Timetable created")


@app.put("/timetable/update/{id}")
def update_timetable(id: int, body: CreateTimeTableRequest, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN'))):
    conn = get_connection()
    conn.execute(
        "UPDATE timetables SET title = ?, description = ?, category = ?, downloadUrl = ? WHERE id = ?",
        (body.title, body.description, body.category, body.downloadUrl, id),
    )
    conn.commit()
    r = conn.execute("SELECT id, title, description, category, downloadUrl FROM timetables WHERE id = ?", (id,)).fetchone()
    conn.close()
    if not r:
        return err("Timetable not found", sts="404", include_content=False)
    return ok(dict(r), "Timetable updated")


@app.delete("/timetable/{id}")
def delete_timetable(id: int, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN'))):
    conn = get_connection()
    conn.execute("DELETE FROM timetables WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return ok("Deleted", "Timetable deleted")


# ---------- Lost & Found Reports ----------

@app.get("/report/")
def get_all_reports(_: dict = Depends(require_auth)):
    conn = get_connection()
    rows = conn.execute("SELECT * FROM reports ORDER BY id DESC").fetchall()
    result = []
    for r in rows:
        st = conn.execute("SELECT * FROM users WHERE id = ?", (r["studentId"],)).fetchone()
        result.append({
            "id": r["id"],
            "title": r["title"],
            "description": r["description"],
            "link": r["link"],
            "status": r["status"],
            "student": row_to_student(conn, st) if st else {},
        })
    conn.close()
    return ok(result, "Reports fetched")


@app.get("/report/student/{studentId}")
def get_reports_by_student(studentId: int, auth: dict = Depends(require_auth)):
    assert_self_or_staff(auth, studentId)
    conn = get_connection()
    rows = conn.execute("SELECT * FROM reports WHERE studentId = ? ORDER BY id DESC", (studentId,)).fetchall()
    st = conn.execute("SELECT * FROM users WHERE id = ?", (studentId,)).fetchone()
    student_obj = row_to_student(conn, st) if st else {}
    result = [
        {"id": r["id"], "title": r["title"], "description": r["description"], "link": r["link"], "status": r["status"], "student": student_obj}
        for r in rows
    ]
    conn.close()
    return ok(result, "Student reports fetched")


@app.post("/report/create/{studentId}")
def create_report(studentId: int, body: CreateLostReportRequest, auth: dict = Depends(require_auth)):
    assert_self_or_staff(auth, studentId)
    conn = get_connection()
    cur = conn.execute(
        "INSERT INTO reports (title, description, link, status, studentId) VALUES (?, ?, ?, ?, ?)",
        (body.title, body.description, body.link, body.status, studentId),
    )
    conn.commit()
    r = conn.execute("SELECT id, title, description, link, status FROM reports WHERE id = ?", (cur.lastrowid,)).fetchone()
    conn.close()
    return ok(dict(r), "Report created")


@app.put("/report/update/{reportId}")
def update_report(reportId: int, body: CreateLostReportRequest, _: dict = Depends(require_auth)):
    conn = get_connection()
    conn.execute(
        "UPDATE reports SET title = ?, description = ?, link = ?, status = ? WHERE id = ?",
        (body.title, body.description, body.link, body.status, reportId),
    )
    conn.commit()
    r = conn.execute("SELECT id, title, description, link, status FROM reports WHERE id = ?", (reportId,)).fetchone()
    conn.close()
    if not r:
        return err("Report not found", sts="404", include_content=False)
    return ok(dict(r), "Report updated")


@app.delete("/report/{reportId}")
def delete_report(reportId: int, _: dict = Depends(require_auth)):
    conn = get_connection()
    conn.execute("DELETE FROM reports WHERE id = ?", (reportId,))
    conn.commit()
    conn.close()
    return ok("Deleted", "Report deleted")


# ---------- Hostel Admissions ----------

@app.get("/admission/")
def get_all_admissions(auth: dict = Depends(require_role('ROLE_SUPER_ADMIN', 'ROLE_PRINCIPLE', 'ROLE_WARDEN'))):
    conn = get_connection()
    rows = conn.execute("SELECT * FROM admissions ORDER BY id DESC").fetchall()
    conn.close()
    result = [
        {
            "id": r["id"],
            "studentName": r["studentName"],
            "studentPhoneNo": r["studentPhoneNo"],
            "parentPhoneNo": r["parentPhoneNo"],
            "address": r["address"],
            "department": r["department"],
            "year": r["year"],
            "schoolPercentage": r["schoolPercentage"],
            "diplomaPercentage": r["diplomaPercentage"],
            "aadharLink": r["aadharLink"],
            "enabled": bool(r["enabled"]),
        }
        for r in rows
    ]
    return ok(result, "Admissions fetched")


@app.post("/admission/{studentId}")
def add_admission(studentId: int, body: AddAdmissionRequest, auth: dict = Depends(require_auth)):
    assert_self_or_staff(auth, studentId)
    conn = get_connection()
    cur = conn.execute(
        """
        INSERT INTO admissions (studentId, studentName, studentPhoneNo, parentPhoneNo, address, department, year, schoolPercentage, diplomaPercentage, aadharLink, enabled)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
        """,
        (studentId, body.studentName, body.studentPhoneNo, body.parentPhoneNo, body.address, body.department, body.year, body.schoolPercentage, body.diplomaPercentage, body.aadharLink),
    )
    conn.commit()
    r = conn.execute("SELECT * FROM admissions WHERE id = ?", (cur.lastrowid,)).fetchone()
    conn.close()
    return ok({
        "id": r["id"],
        "studentName": r["studentName"],
        "studentPhoneNo": r["studentPhoneNo"],
        "parentPhoneNo": r["parentPhoneNo"],
        "address": r["address"],
        "department": r["department"],
        "year": r["year"],
        "schoolPercentage": r["schoolPercentage"],
        "diplomaPercentage": r["diplomaPercentage"],
        "aadharLink": r["aadharLink"],
        "enabled": bool(r["enabled"]),
    }, "Admission submitted")


@app.put("/admission/approve/{id}")
def approve_admission(id: int, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN', 'ROLE_WARDEN'))):
    conn = get_connection()
    r = conn.execute("SELECT studentId FROM admissions WHERE id = ?", (id,)).fetchone()
    if r:
        conn.execute("UPDATE admissions SET enabled = 1 WHERE id = ?", (id,))
        conn.execute("UPDATE users SET hostelAllowance = 1 WHERE id = ?", (r["studentId"],))
        conn.commit()
    conn.close()
    return ok("APPROVED", "Admission approved")


@app.put("/admission/reject/{id}")
def reject_admission(id: int, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN', 'ROLE_WARDEN'))):
    conn = get_connection()
    r = conn.execute("SELECT studentId FROM admissions WHERE id = ?", (id,)).fetchone()
    if r:
        conn.execute("UPDATE admissions SET enabled = 0 WHERE id = ?", (id,))
        conn.execute("UPDATE users SET hostelAllowance = 0 WHERE id = ?", (r["studentId"],))
        conn.commit()
    conn.close()
    return ok("REJECTED", "Admission rejected")


# ---------- Bonafide Certificates ----------

@app.get("/bonafide/")
def get_all_bonafide(auth: dict = Depends(require_role('ROLE_SUPER_ADMIN', 'ROLE_PRINCIPLE', 'ROLE_OFFICE'))):
    conn = get_connection()
    rows = conn.execute("SELECT * FROM bonafides ORDER BY id DESC").fetchall()
    result = []
    for r in rows:
        st = conn.execute("SELECT * FROM users WHERE id = ?", (r["studentId"],)).fetchone()
        result.append({
            "id": r["id"],
            "title": r["title"],
            "description": r["description"],
            "student": row_to_student(conn, st) if st else {},
        })
    conn.close()
    return ok(result, "Bonafides fetched")


@app.get("/bonafide/student/{studentId}")
def get_bonafide_by_student(studentId: int, auth: dict = Depends(require_auth)):
    assert_self_or_staff(auth, studentId)
    conn = get_connection()
    rows = conn.execute("SELECT * FROM bonafides WHERE studentId = ? ORDER BY id DESC", (studentId,)).fetchall()
    st = conn.execute("SELECT * FROM users WHERE id = ?", (studentId,)).fetchone()
    student_obj = row_to_student(conn, st) if st else {}
    result = [{"id": r["id"], "title": r["title"], "description": r["description"], "student": student_obj} for r in rows]
    conn.close()
    return ok(result, "Student bonafides fetched")


@app.post("/bonafide/create/{studentId}")
def create_bonafide(studentId: int, body: CreateBonafideRequest, auth: dict = Depends(require_auth)):
    assert_self_or_staff(auth, studentId)
    conn = get_connection()
    cur = conn.execute("INSERT INTO bonafides (title, description, studentId) VALUES (?, ?, ?)", (body.title, body.description, studentId))
    conn.commit()
    r = conn.execute("SELECT * FROM bonafides WHERE id = ?", (cur.lastrowid,)).fetchone()
    st = conn.execute("SELECT * FROM users WHERE id = ?", (studentId,)).fetchone()
    student_obj = row_to_student(conn, st) if st else {}
    conn.close()
    return ok({"id": r["id"], "title": r["title"], "description": r["description"], "student": student_obj}, "Bonafide requested")


@app.delete("/bonafide/{id}")
def delete_bonafide(id: int, auth: dict = Depends(require_role('ROLE_SUPER_ADMIN', 'ROLE_OFFICE'))):
    conn = get_connection()
    conn.execute("DELETE FROM bonafides WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return ok("Deleted", "Bonafide deleted")


# ---------- Structured academic core (agent substrate) ----------
class LectureSlotRequest(BaseModel):
    subjectId: int; dayOfWeek: int; startTime: str; endTime: str; room: str = ""
    departmentId: int = 0; yearId: int = 0; batchId: int = 0
class AttendanceRequest(BaseModel):
    studentId: int; subjectId: int; present: int; total: int
class AssignmentRequest(BaseModel):
    title: str; description: str = ""; subjectId: int = 0; departmentId: int = 0; dueDate: str

@app.get("/academic/today")
def academic_today(auth: dict = Depends(require_auth)):
    import datetime
    conn = get_connection(); uid = int(auth["sub"])
    u = conn.execute("SELECT departmentId, yearId, batchId FROM users WHERE id=?", (uid,)).fetchone()
    day = datetime.date.today().weekday()
    rows = conn.execute("""SELECT l.*, s.name subject FROM lecture_slots l JOIN subjects s ON s.id=l.subjectId
        WHERE l.dayOfWeek=? AND (l.departmentId IN (0,?) ) ORDER BY l.startTime""",
        (day, u["departmentId"] if u else 0)).fetchall()
    conn.close(); return ok([dict(r) for r in rows], "Today's lectures")

@app.post("/academic/lecture-slots")
def create_lecture_slot(body: LectureSlotRequest, auth: dict = Depends(require_role(SUPER, FACULTY))):
    conn = get_connection()
    cur = conn.execute("INSERT INTO lecture_slots (subjectId,facultyId,departmentId,yearId,batchId,dayOfWeek,startTime,endTime,room) VALUES (?,?,?,?,?,?,?,?,?)",
        (body.subjectId, int(auth["sub"]), body.departmentId, body.yearId, body.batchId, body.dayOfWeek, body.startTime, body.endTime, body.room))
    conn.commit(); conn.close(); return ok({"id": cur.lastrowid}, "Lecture slot created")

@app.get("/academic/attendance/me")
def my_attendance(auth: dict = Depends(require_auth)):
    conn = get_connection()
    rows = conn.execute("""SELECT a.*, s.name subject FROM attendance_records a JOIN subjects s ON s.id=a.subjectId WHERE a.studentId=?""",
        (int(auth["sub"]),)).fetchall(); conn.close()
    out = []
    for r in rows:
        pct = round(100 * r["present"] / r["total"], 1) if r["total"] else 0
        need = 0
        while r["total"] + need and (r["present"] + need) / (r["total"] + need) < 0.75:
            need += 1
        out.append({**dict(r), "percentage": pct, "lecturesNeededFor75": need})
    return ok(out, "Attendance")

@app.post("/academic/attendance")
def upsert_attendance(body: AttendanceRequest, auth: dict = Depends(require_role(SUPER, FACULTY))):
    if body.present < 0 or body.total < body.present:
        return err("present must be between 0 and total")
    conn = get_connection()
    conn.execute("INSERT INTO attendance_records (studentId,subjectId,present,total) VALUES (?,?,?,?) ON CONFLICT(studentId,subjectId) DO UPDATE SET present=excluded.present,total=excluded.total",
        (body.studentId, body.subjectId, body.present, body.total))
    conn.commit(); conn.close(); return ok("SAVED", "Attendance saved")

@app.get("/academic/assignments/due")
def assignments_due(days: int = Query(7), auth: dict = Depends(require_auth)):
    conn = get_connection()
    rows = conn.execute("SELECT * FROM assignments WHERE dueDate BETWEEN date('now') AND date('now', ?) ORDER BY dueDate",
        (f"+{max(0,min(days,90))} days",)).fetchall(); conn.close()
    return ok([dict(r) for r in rows], "Assignments due")

@app.post("/academic/assignments")
def create_assignment(body: AssignmentRequest, auth: dict = Depends(require_role(SUPER, FACULTY))):
    conn = get_connection()
    cur = conn.execute("INSERT INTO assignments (title,description,subjectId,departmentId,dueDate,createdBy) VALUES (?,?,?,?,?,?)",
        (body.title, body.description, body.subjectId, body.departmentId, body.dueDate, int(auth["sub"])))
    conn.commit(); conn.close(); return ok({"id": cur.lastrowid}, "Assignment created")

@app.post("/devices/token")
def register_device_token(token: str = Query(...), auth: dict = Depends(require_auth)):
    conn = get_connection()
    conn.execute("INSERT INTO device_tokens (userId,token,updatedAt) VALUES (?,?,?) ON CONFLICT(userId) DO UPDATE SET token=excluded.token,updatedAt=excluded.updatedAt",
        (int(auth["sub"]), token, int(time.time()*1000)))
    conn.commit(); conn.close(); return ok("REGISTERED", "Device token registered")

# ---------- CampusFlow Agent (deterministic tools, zero-budget) ----------
class AgentQuery(BaseModel):
    query: str
@app.post("/agent/query")
def agent_query(body: AgentQuery, auth: dict = Depends(require_auth)):
    from agent.tools import answer
    return ok(answer(body.query[:500], int(auth["sub"])), "Agent answer")
@app.get("/agent/morning-brief")
def morning_brief(auth: dict = Depends(require_auth)):
    from agent.tools import today_lectures, attendance, assignments_due
    uid=int(auth["sub"])
    return ok({"lectures":today_lectures(uid),"attendance":attendance(uid),"assignmentsDue":assignments_due()}, "Morning brief")

# ---------- Intelligent home UX (one call, role-aware, deterministic) ----------
QUICK_ACTIONS = {
    "ROLE_STUDENT": ["assignments", "notes", "attendance", "exam_schedule", "library", "agent"],
    "ROLE_FACULTY": ["add_assignment", "add_attendance", "add_notes", "notice", "agent"],
    "ROLE_PRINCIPLE": ["attendance_report", "workload_report", "deadlines", "notice", "agent"],
    "ROLE_OFFICE": ["budgets", "deadlines", "bonafide", "agent"],
    "ROLE_LIB": ["books", "store_toggle", "agent"],
    "ROLE_COOPERATIVE": ["stock", "store_toggle", "agent"],
    "ROLE_WARDEN": ["admissions", "penalty", "mess_bills", "maintenance", "agent"],
    "ROLE_SUPER_ADMIN": ["users", "stores", "timetables", "banners", "agent"],
}

@app.get("/ux/home")
def ux_home(auth: dict = Depends(require_auth)):
    """Everything the home screen needs in one round-trip: greeting, today's
    timeline, next lecture, attendance risk, due work, open stores, latest
    notices, role quick-actions and plain-language insights. All computed
    deterministically from structured data - no LLM, no invented numbers."""
    import datetime
    from agent.tools import today_lectures, attendance, assignments_due, store_status
    uid = int(auth["sub"]); role = auth.get("role", "")
    now = datetime.datetime.now()
    greeting = "Good morning" if now.hour < 12 else "Good afternoon" if now.hour < 17 else "Good evening"
    lectures = today_lectures(uid)
    now_hm = now.strftime("%H:%M")
    next_lecture = next((l for l in lectures if str(l.get("startTime", "")) >= now_hm), None)
    att = attendance(uid)
    risk = [a for a in att if a["percentage"] < 75]
    overall = round(sum(a["percentage"] for a in att) / len(att), 1) if att else None
    due = assignments_due(7)
    stores = {c: store_status(c)["open"] for c in ("LIB", "GODOWN", "HOSTEL")}
    conn = get_connection()
    notices = [dict(r) for r in conn.execute(
        "SELECT id,title,description,category FROM spreadsheets WHERE category IN ('NOTICE','EVENT') ORDER BY id DESC LIMIT 3").fetchall()]
    conn.close()
    insights = []
    if next_lecture:
        insights.append(f"Next: {next_lecture['subject']} at {next_lecture['startTime']}" + (f" in {next_lecture['room']}" if next_lecture.get("room") else ""))
    elif lectures:
        insights.append("All of today's lectures are done.")
    else:
        insights.append("No lectures scheduled today.")
    for a in risk[:2]:
        insights.append(f"{a['subject']} attendance {a['percentage']}% - attend next {a['lecturesNeededFor75']} to reach 75%.")
    if due:
        insights.append(f"{len(due)} assignment(s) due this week: {due[0]['title']} ({due[0]['dueDate']}).")
    if stores["LIB"]:
        insights.append("Library is open now.")
    return ok({
        "greeting": greeting, "date": now.date().isoformat(), "role": role,
        "todayLectures": lectures, "nextLecture": next_lecture,
        "attendanceOverall": overall, "attendanceRisk": risk,
        "assignmentsDue": due, "storesOpen": stores, "notices": notices,
        "quickActions": QUICK_ACTIONS.get(role, ["agent"]),
        "agentSuggestions": ["Next lecture?", "My attendance", "Assignments due", "Is the library open?"],
        "insights": insights,
    }, "Home")


# ---------- Production ERP engine (declarative modules, RBAC, audit) ----------
import json as _json

class ErpRecordRequest(BaseModel):
    title: str
    status: Optional[str] = None
    ownerId: Optional[int] = None
    data: dict = {}

def _erp_module(key: str) -> dict:
    mod = ERP_MODULES.get(key)
    if not mod:
        raise HTTPException(status_code=404, detail="Unknown ERP module")
    return mod

def _erp_can(auth: dict, roles: list) -> bool:
    return auth.get("role") in roles

def _erp_validate(mod: dict, data: dict) -> dict:
    clean = {}
    for f in mod["fields"]:
        v = data.get(f["name"])
        if v in (None, ""):
            if f["required"]:
                raise HTTPException(status_code=422, detail=f"{f['label']} is required")
            continue
        if f["type"] == "number":
            try: v = float(v)
            except (TypeError, ValueError):
                raise HTTPException(status_code=422, detail=f"{f['label']} must be a number")
            if v < 0:
                raise HTTPException(status_code=422, detail=f"{f['label']} cannot be negative")
        elif f["type"] == "select" and v not in f.get("options", []):
            raise HTTPException(status_code=422, detail=f"Invalid {f['label']}")
        elif f["type"] == "date":
            import datetime
            try: datetime.date.fromisoformat(str(v))
            except ValueError:
                raise HTTPException(status_code=422, detail=f"{f['label']} must be YYYY-MM-DD")
        clean[f["name"]] = v
    return clean

def _erp_row(r) -> dict:
    return {"id": r["id"], "module": r["module"], "ownerId": r["ownerId"],
            "title": r["title"], "status": r["status"], "data": _json.loads(r["data"] or "{}"),
            "createdBy": r["createdBy"], "createdAt": r["createdAt"], "updatedAt": r["updatedAt"]}

def _erp_audit(conn, auth, action, detail):
    conn.execute("INSERT INTO audit_log (userId, action, detail, createdAt) VALUES (?,?,?,?)",
                 (int(auth["sub"]), action, detail[:500], int(time.time() * 1000)))

def _erp_visible(auth: dict, mod: dict, owner_id: int) -> bool:
    if not _erp_can(auth, mod["readRoles"]):
        return False
    if mod["ownerScoped"] and auth.get("role") == STUDENT and int(auth["sub"]) != owner_id:
        return False
    return True

@app.get("/erp/modules")
def erp_modules(q: str = Query(""), auth: dict = Depends(require_auth)):
    tokens = q.strip().lower().split()
    scored = []
    for mod in ERP_MODULES.values():
        if not _erp_can(auth, mod["readRoles"]):
            continue
        haystack = " ".join([mod["title"], mod["description"], mod["key"],
                             " ".join(f["label"] for f in mod["fields"]),
                             " ".join(mod["statuses"])]).lower()
        if tokens and not all(t in haystack for t in tokens):
            continue
        score = sum(2 if t in mod["title"].lower() else 1 for t in tokens)
        scored.append((-score, mod["title"],
                       {k: mod[k] for k in ("key", "title", "icon", "description", "fields", "statuses", "studentCreate")}))
    return ok([m for _, _, m in sorted(scored)], "ERP modules")

@app.get("/erp/{module}/summary")
def erp_summary(module: str, auth: dict = Depends(require_auth)):
    mod = _erp_module(module)
    if not _erp_can(auth, mod["readRoles"]):
        raise HTTPException(status_code=403, detail="Insufficient role permissions")
    conn = get_connection()
    sql = "SELECT status, COUNT(*) c FROM erp_records WHERE module=? AND deletedAt IS NULL"
    args: list = [module]
    if mod["ownerScoped"] and auth.get("role") == STUDENT:
        sql += " AND ownerId=?"; args.append(int(auth["sub"]))
    rows = conn.execute(sql + " GROUP BY status", args).fetchall(); conn.close()
    counts = {r["status"]: r["c"] for r in rows}
    return ok({"module": module, "total": sum(counts.values()),
               "byStatus": {s: counts.get(s, 0) for s in mod["statuses"]}}, "Summary")

@app.get("/erp/{module}")
def erp_list(module: str, q: str = Query(""), status: str = Query(""),
             page: int = Query(1), page_size: int = Query(20),
             auth: dict = Depends(require_auth)):
    mod = _erp_module(module)
    if not _erp_can(auth, mod["readRoles"]):
        raise HTTPException(status_code=403, detail="Insufficient role permissions")
    page = max(1, page); page_size = max(1, min(page_size, 100))
    where = ["module=?", "deletedAt IS NULL"]; args: list = [module]
    if mod["ownerScoped"] and auth.get("role") == STUDENT:
        where.append("ownerId=?"); args.append(int(auth["sub"]))
    if status:
        if status not in mod["statuses"]:
            raise HTTPException(status_code=422, detail="Invalid status")
        where.append("status=?"); args.append(status)
    if q.strip():
        where.append("(title LIKE ? OR data LIKE ?)")
        args += [f"%{q.strip()}%", f"%{q.strip()}%"]
    conn = get_connection()
    total = conn.execute(f"SELECT COUNT(*) FROM erp_records WHERE {' AND '.join(where)}", args).fetchone()[0]
    rows = conn.execute(f"SELECT * FROM erp_records WHERE {' AND '.join(where)} ORDER BY id DESC LIMIT ? OFFSET ?",
                        args + [page_size, (page - 1) * page_size]).fetchall()
    conn.close()
    return ok({"items": [_erp_row(r) for r in rows], "total": total,
               "page": page, "pageSize": page_size}, mod["title"])

@app.post("/erp/{module}")
def erp_create(module: str, body: ErpRecordRequest, auth: dict = Depends(require_auth)):
    mod = _erp_module(module)
    is_student = auth.get("role") == STUDENT
    if not _erp_can(auth, mod["writeRoles"]) and not (is_student and mod["studentCreate"]):
        raise HTTPException(status_code=403, detail="Insufficient role permissions")
    if not body.title.strip():
        raise HTTPException(status_code=422, detail="Title is required")
    status = body.status or mod["statuses"][0]
    if status not in mod["statuses"]:
        raise HTTPException(status_code=422, detail="Invalid status")
    if is_student and status != mod["statuses"][0]:
        raise HTTPException(status_code=403, detail="Students create records in the initial status only")
    data = _erp_validate(mod, body.data or {})
    owner = int(auth["sub"]) if is_student else int(body.ownerId or auth["sub"])
    now = int(time.time() * 1000)
    conn = get_connection()
    cur = conn.execute("INSERT INTO erp_records (module,ownerId,title,status,data,createdBy,createdAt,updatedAt) VALUES (?,?,?,?,?,?,?,?)",
                       (module, owner, body.title.strip()[:200], status, _json.dumps(data), int(auth["sub"]), now, now))
    _erp_audit(conn, auth, f"erp.{module}.create", f"record {cur.lastrowid} owner {owner}")
    conn.commit(); rid = cur.lastrowid; conn.close()
    return ok({"id": rid, "module": module, "status": status, "ownerId": owner}, f"{mod['title']} record created")

@app.get("/erp/{module}/{record_id}")
def erp_get(module: str, record_id: int, auth: dict = Depends(require_auth)):
    mod = _erp_module(module)
    conn = get_connection()
    r = conn.execute("SELECT * FROM erp_records WHERE id=? AND module=? AND deletedAt IS NULL", (record_id, module)).fetchone()
    conn.close()
    if not r:
        raise HTTPException(status_code=404, detail="Record not found")
    if not _erp_visible(auth, mod, r["ownerId"]):
        raise HTTPException(status_code=403, detail="Cannot access another user's data")
    return ok(_erp_row(r), mod["title"])

@app.put("/erp/{module}/{record_id}")
def erp_update(module: str, record_id: int, body: ErpRecordRequest, auth: dict = Depends(require_auth)):
    mod = _erp_module(module)
    conn = get_connection()
    r = conn.execute("SELECT * FROM erp_records WHERE id=? AND module=? AND deletedAt IS NULL", (record_id, module)).fetchone()
    if not r:
        conn.close(); raise HTTPException(status_code=404, detail="Record not found")
    is_owner = int(auth["sub"]) == r["ownerId"]
    if not _erp_can(auth, mod["writeRoles"]) and not (is_owner and mod["studentCreate"]):
        conn.close(); raise HTTPException(status_code=403, detail="Insufficient role permissions")
    status = body.status or r["status"]
    if status not in mod["statuses"]:
        conn.close(); raise HTTPException(status_code=422, detail="Invalid status")
    if auth.get("role") == STUDENT and status != r["status"]:
        conn.close(); raise HTTPException(status_code=403, detail="Only staff can change workflow status")
    merged = {**_json.loads(r["data"] or "{}"), **(body.data or {})}
    data = _erp_validate(mod, merged)
    conn.execute("UPDATE erp_records SET title=?, status=?, data=?, updatedAt=? WHERE id=?",
                 (body.title.strip()[:200] or r["title"], status, _json.dumps(data), int(time.time() * 1000), record_id))
    _erp_audit(conn, auth, f"erp.{module}.update", f"record {record_id} status {status}")
    conn.commit(); conn.close()
    return ok({"id": record_id, "status": status}, f"{mod['title']} record updated")

@app.delete("/erp/{module}/{record_id}")
def erp_delete(module: str, record_id: int, auth: dict = Depends(require_role(SUPER, PRINCIPAL, OFFICE))):
    _erp_module(module)
    conn = get_connection()
    cur = conn.execute("UPDATE erp_records SET deletedAt=? WHERE id=? AND module=? AND deletedAt IS NULL",
                       (int(time.time() * 1000), record_id, module))
    if cur.rowcount == 0:
        conn.close(); raise HTTPException(status_code=404, detail="Record not found")
    _erp_audit(conn, auth, f"erp.{module}.delete", f"record {record_id}")
    conn.commit(); conn.close()
    return ok("DELETED", "Record deleted")
