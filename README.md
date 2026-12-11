# CampusFlow — Integrated College Management App

**CampusFlow** (`com.taskease.collegeapp`) is a full-stack, role-based college management system consisting of a **Kotlin Android client** and a **FastAPI + SQLite local REST backend** supporting **8 institutional roles**:

- `ROLE_SUPER_ADMIN` — Users, Departments, Years, Batches, Timetables, Banners, Stores
- `ROLE_PRINCIPLE` — Attendance Reports, Workload Reports, Principal Notices, Deadlines
- `ROLE_FACULTY` — Assignments, Notes, Spreadsheets, Attendance, Workload, Notices
- `ROLE_STUDENT` — Academics, Library, Co-op Store, Hostel, Bonafide, Lost & Found
- `ROLE_OFFICE` — Budgets, Deadlines, Bonafide Approvals
- `ROLE_LIB` — Library Open/Close Status & Book Catalog
- `ROLE_COOPERATIVE` — Co-op Store Status & Stock Inventory
- `ROLE_WARDEN` — Hostel Admissions, Mess Menus, Attendance, Maintenance & Penalties

---

## Project Structure

```text
CampusFlow/
├── app/                         # Android Kotlin application (XML + ViewBinding + Retrofit)
├── backend/                     # FastAPI + SQLite REST server (70+ endpoints, JWT auth, seeded data)
│   ├── main.py
│   ├── database.py
│   ├── test_api.py
│   └── requirements.txt
├── CampusFlow_Project_Report.md
├── build.gradle.kts
└── settings.gradle.kts
```

---

## 1. Run the Local Backend (FastAPI + SQLite)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\uvicorn.exe main:app --host 0.0.0.0 --port 8080
```

- Interactive API docs: `http://127.0.0.1:8080/docs`
- SQLite database (`backend/campusflow.db`) is created and seeded automatically on first startup.
- Run API tests: `.\.venv\Scripts\python.exe test_api.py`

### Seeded Demo Accounts (Password for all: `Pass@123`)

| Role | Email | Password |
| :--- | :--- | :--- |
| Super Admin | `admin@campusflow.edu` | `Pass@123` |
| Principal | `principal@campusflow.edu` | `Pass@123` |
| Faculty | `faculty@campusflow.edu` | `Pass@123` |
| Student | `student@campusflow.edu` | `Pass@123` |
| Office | `office@campusflow.edu` | `Pass@123` |
| Librarian | `librarian@campusflow.edu` | `Pass@123` |
| Co-op Store | `store@campusflow.edu` | `Pass@123` |
| Hostel Warden | `warden@campusflow.edu` | `Pass@123` |

---

## 2. Run the Android App

`app/build.gradle.kts` configures `BuildConfig.BASE_URL` to `http://127.0.0.1:8080/` by default.

### On a Physical Phone (USB Debugging)
```powershell
adb reverse tcp:8080 tcp:8080
.\gradlew.bat installDebug
```

### On an Android Emulator
Update `BASE_URL` in `app/build.gradle.kts` to `"http://10.0.2.2:8080/"` and run:
```powershell
.\gradlew.bat installDebug
```
