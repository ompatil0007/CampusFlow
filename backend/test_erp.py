import os, tempfile
from pathlib import Path
_tmp=Path(tempfile.gettempdir())/"campusflow_erp_test.db"
if _tmp.exists(): _tmp.unlink()
os.environ["CAMPUSFLOW_DB_PATH"]=str(_tmp)
from fastapi.testclient import TestClient
from main import app
EXPECTED=["transport","resource-sharing","registration","quiz","project-monitoring","ptg","no-dues","my-timetable","hostel","grievance","feedback","examination","event","certificate","assignment","accounts","academics",]
def run():
    with TestClient(app) as c:
        def hdr(email):
            r=c.post("/auth/login",json={"email":email,"password":"Pass@123"}).json()
            return {"Authorization":"Bearer "+r["CONTENT"]["token"]}
        admin,student=hdr("admin@campusflow.edu"),hdr("student@campusflow.edu")
        mods=c.get("/erp/modules",headers=student).json()["CONTENT"]
        keys={m["key"] for m in mods}
        for key in EXPECTED: assert key in keys, key
        assert c.get("/erp/modules?q=zzz-no-match",headers=student).json()["CONTENT"]==[]
        assert c.get("/erp/modules?q=bus%20route",headers=student).json()["CONTENT"][0]["key"]=="transport"
        for key in EXPECTED:
            assert c.get(f"/erp/{key}",headers=student).status_code==200, key
            assert c.get(f"/erp/{key}/summary",headers=student).json()["STS"]=="200", key
            assert c.get(f"/erp/{key}").status_code==401, key
        assert c.get("/erp/unknown-module",headers=admin).status_code==404
    print("ERP_TESTS_PASSED", len(EXPECTED))
if __name__=="__main__": run()
