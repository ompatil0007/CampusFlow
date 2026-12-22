<div align="center">

# 🎓 CampusFlow

### Integrated Role-Based College Management System (Android + FastAPI + SQLite)

[![Kotlin](https://img.shields.io/badge/Kotlin-1.9.24-7F52FF?style=for-the-badge&logo=kotlin&logoColor=white)](https://kotlinlang.org/)
[![Android](https://img.shields.io/badge/Android-SDK%2027--35-3DDC84?style=for-the-badge&logo=android&logoColor=white)](https://developer.android.com/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![SQLite](https://img.shields.io/badge/SQLite-3-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![Firebase](https://img.shields.io/badge/Firebase-FCM%20%26%20Storage-FFCA28?style=for-the-badge&logo=firebase&logoColor=black)](https://firebase.google.com/)
[![JWT](https://img.shields.io/badge/Auth-JWT%20HS256-000000?style=for-the-badge&logo=jsonwebtokens&logoColor=white)](https://jwt.io/)

**CampusFlow** (`com.taskease.collegeapp`) digitizes and unifies daily academic, administrative, library, co-operative store, and hostel operations into a single mobile platform connecting **8 campus stakeholders** through a custom **RESTful backend**.

[Features & Roles](#-core-functions--8-role-access-matrix) • [Tech Stack](#-tools--technologies-used) • [Run Locally](#-how-to-run-locally) • [Host on a Server](#-how-to-host-on-a-server) • [Developer](#-about-the-developer)

</div>

---

## 👨‍💻 About the Developer

Hi! I'm **Om Patil** ([@ompatil0007](https://github.com/ompatil0007)), the sole developer behind this **CampusFlow** full-stack distribution.

- **GitHub:** [github.com/ompatil0007](https://github.com/ompatil0007)
- **Email:** [om709528@gmail.com](mailto:om709528@gmail.com)
- **Role:** Sole Developer — Android Architecture, REST API Design & Implementation, Database Schema & Seeding, Local/Cloud Deployment Setup

---

## ✨ Core Functions & 8-Role Access Matrix

CampusFlow dynamically renders a role-specific dashboard (`HomeFragment.kt`) upon login based on the authenticated user's `ROLE` and JWT session:

| Role | Stakeholder | Key Capabilities |
| :--- | :--- | :--- |
| `ROLE_SUPER_ADMIN` | **System Administrator** | Create/view users across all roles, manage departments, academic years & batches, publish home banners, manage timetables, and configure campus stores |
| `ROLE_PRINCIPLE` | **College Principal** | Review faculty workload & attendance reports, publish principal notices, and create/update institutional deadlines |
| `ROLE_FACULTY` | **Teaching Faculty** | Upload and manage assignments, lecture notes, spreadsheets, notices, student/teacher attendance, and weekly workload reports |
| `ROLE_STUDENT` | **Student** | View assignments, notes, spreadsheets, attendance, exam schedules & results; check live Library/Co-op Store status, apply for hostel admission, view mess menus/penalties, request bonafide certificates, and post Lost & Found reports |
| `ROLE_OFFICE` | **Administrative Office** | Manage and track institutional budgets, view deadlines, and review/approve/delete student bonafide certificate requests |
| `ROLE_LIB` | **Librarian** | Toggle live **Library Open/Close** status (`LIB`) and add, update, or remove books from the digital catalog |
| `ROLE_COOPERATIVE` | **Co-op Store Manager** | Toggle live **Godown/Store Open/Close** status (`GODOWN`) and manage store stock items & availability |
| `ROLE_WARDEN` | **Hostel Warden** | Toggle **Hostel Admission** status (`HOSTEL`), approve/reject hostel admission applications, and upload mess menus, hostel attendance, maintenance logs, and penalties |

### Cross-Cutting Capabilities
- **JWT Authentication & Session Persistence:** Token-based auth (`HS256`, server-side RBAC + ownership checks) stored in EncryptedSharedPreferences.
- **OTP Password Recovery:** Hashed, single-use, rate-limited OTP; never returned by the API; password change requires a valid OTP.
- **CampusFlow Agent (new):** deterministic, zero-budget campus assistant — `POST /agent/query` ("next lecture", "my attendance", "assignments due", "library open?") and `GET /agent/morning-brief`. Math/dates are code, answers cite source rows, unknown questions say so.
- **Structured academic core (new):** subjects, lecture slots, per-subject attendance with 75% calculator, assignments with due dates (`/academic/*`) — the data layer the agent runs on.
- **Push Notifications & Media:** Firebase Cloud Messaging (`MyFirebaseMessagingService`) and Firebase Storage integration.

---

## 🏗 System Architecture

```mermaid
flowchart TB
    User["Campus User (8 Roles)"] --> Auth["Login / Register / OTP Reset"]
    Auth --> Prefs["SharedPreferencesManager (JWT & Role)"]
    Prefs --> Home["HomeActivity & HomeFragment (Role Router)"]

    Home --> Roles["8 Role Dashboards (Admin / Principal / Faculty / Student / Office / Library / Store / Warden)"]
    Roles --> Retrofit["Retrofit 2.11 + OkHttp Logging + BuildConfig.BASE_URL"]
    Retrofit --> API["FastAPI REST Server (70+ Endpoints, JWT Auth)"]
    API --> DB[("SQLite Database (campusflow.db)")]

    Home --> FCM["Firebase Cloud Messaging"]
    Roles --> FStorage["Firebase Storage"]
```

---

## 🛠 Tools & Technologies Used

### 📱 Android Client (`app/`)
| Category | Technology / Library | Version |
| :--- | :--- | :--- |
| **Language & JVM** | Kotlin / Java Compatibility | `1.9.24` (JVM `11`) |
| **Build System** | Android Gradle Plugin (AGP) & Gradle | AGP `8.8.1` / Gradle `8.11.1` |
| **Android SDK** | Min / Target / Compile SDK | `minSdk 27` / `targetSdk 34` / `compileSdk 35` |
| **UI & Layout** | Android XML Views, ViewBinding, Material Components, ConstraintLayout, ViewPager2 | Material `1.12.0`, ConstraintLayout `2.2.0`, ViewPager2 `1.1.0` |
| **Navigation & Lifecycle** | AndroidX Navigation Fragment/UI, LiveData, ViewModel | Navigation `2.8.5`, Lifecycle `2.8.7` |
| **Networking** | Retrofit, Gson Converter, OkHttp Logging Interceptor | Retrofit `2.11.0`, OkHttp `5.0.0-alpha.11` |
| **Cloud & Notifications** | Firebase BoM, Firebase Messaging (FCM), Firebase Storage | BoM `33.7.0`, FCM `24.1.0`, Storage `21.0.1` |
| **Media & UX Utilities** | Glide (`kapt`), Lottie, CircleImageView, OtpView, PermissionX | Glide `4.16.0`, Lottie `6.3.0`, CircleImageView `3.1.0`, OtpView `v1.1.2-ktx`, PermissionX `1.8.1` |
| **Testing** | JUnit, AndroidX JUnit, Espresso | JUnit `4.13.2`, AndroidX JUnit `1.2.1`, Espresso `3.6.1` |

### ⚙ Backend & Database (`backend/`)
| Category | Technology | Purpose |
| :--- | :--- | :--- |
| **Web Framework** | **FastAPI** (`>=0.115.0`) | High-performance async Python REST API + auto-generated OpenAPI/Swagger UI (`/docs`) |
| **ASGI Server** | **Uvicorn** (`>=0.32.0`) | Production-ready ASGI server |
| **Database** | **SQLite 3** (`sqlite3`) | Zero-configuration relational database (`campusflow.db`) with auto-schema creation & seed data |
| **Authentication** | **PyJWT** (`>=2.9.0`) | Stateless JWT (`HS256`) bearer token signing & verification + SHA-256 password hashing |
| **Validation & Testing** | **Pydantic** & **HTTPX** (`>=0.27.0`) | Strict request schema validation & FastAPI `TestClient` integration tests (`test_api.py`) |

### 🧰 Development & Tooling
- **IDE:** Android Studio & VS Code
- **Device & Build Tools:** Android SDK Platform-Tools (`adb`), Android Emulator, GitHub CLI (`gh`), PowerShell automation (`start_local.ps1`)

---

## 📁 Project Structure

```text
CampusFlow/
├── app/                              # Android Kotlin application (Activities, Adapters, Models, Retrofit, XML)
│   ├── build.gradle.kts              # Defines BuildConfig.BASE_URL & Android dependencies
│   └── src/main/res/xml/network_security_config.xml
├── backend/                          # Local & deployable FastAPI + SQLite REST server
│   ├── main.py                       # 70+ REST endpoints matching ApiInterface.kt
│   ├── database.py                   # SQLite schema initialization & 8-role seed data
│   ├── test_api.py                   # Automated API integration test suite
│   └── requirements.txt              # Python dependencies
├── start_local.ps1                   # One-command launcher: ADB port forwarding + FastAPI server
├── CampusFlow_Project_Report.md      # Detailed technical project report
├── build.gradle.kts
└── settings.gradle.kts
```

---

## 🚀 How to Run Locally

### Prerequisites
- **Android Studio** (or JDK 17/21 + Android SDK Platform `android-35`)
- **Python 3.10+**
- An **Android Phone** (with USB Debugging enabled) or an **Android Emulator**

### Step 1: Start the Local Backend & Database
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\uvicorn.exe main:app --host 0.0.0.0 --port 8080
```
- SQLite (`backend/campusflow.db`) is **automatically created and seeded** on first startup.
- Interactive Swagger API docs: `http://127.0.0.1:8080/docs`
- Run the automated API test suite:
  ```powershell
  .\.venv\Scripts\python.exe test_api.py
  ```

### Step 2: Run the Android App
`app/build.gradle.kts` sets `BuildConfig.BASE_URL` to `"http://127.0.0.1:8080/"` by default.

#### Option A — Physical Android Phone (Recommended)
Run the included launcher script from the project root (forwards `tcp:8080` to your phone and starts the backend):
```powershell
.\start_local.ps1
```
Then build and install the APK in another terminal (or click **Run** in Android Studio):
```powershell
.\gradlew.bat installDebug
```

#### Option B — Android Emulator
1. In `app/build.gradle.kts`, change `BASE_URL` to `"http://10.0.2.2:8080/"`.
2. Start your emulator and run `.\gradlew.bat installDebug` (or click **Run** in Android Studio).

### 🔑 Seeded Demo Accounts — LOCAL DEV ONLY, never host this DB (Password for all: `Pass@123`)

| Role | Email | Password |
| :--- | :--- | :--- |
| **Super Admin** | `admin@campusflow.edu` | `Pass@123` |
| **Principal** | `principal@campusflow.edu` | `Pass@123` |
| **Faculty** | `faculty@campusflow.edu` | `Pass@123` |
| **Student** | `student@campusflow.edu` | `Pass@123` |
| **Office** | `office@campusflow.edu` | `Pass@123` |
| **Librarian** | `librarian@campusflow.edu` | `Pass@123` |
| **Co-op Store** | `store@campusflow.edu` | `Pass@123` |
| **Hostel Warden** | `warden@campusflow.edu` | `Pass@123` |

---

## 🌐 How to Host on a Server

You can deploy `backend/` to any cloud platform (**Railway**, **Render**, **Fly.io**, or an **Ubuntu VPS**) and point the Android app to your live HTTPS URL.

### 1. Environment Variables
Set these on your hosting platform:
- `CAMPUSFLOW_JWT_SECRET` — A strong random secret key for signing JWTs.
- `CAMPUSFLOW_DB_PATH` — Persistent volume path for SQLite (e.g., `/data/campusflow.db`).

### 2. Option A: Deploy to Railway / Render
1. Connect your GitHub repo (`ompatil0007/CampusFlow`) and set the **Root Directory** to `backend`.
2. **Build Command:** `pip install -r requirements.txt`
3. **Start Command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`
4. Attach a persistent volume at `/data` and set `CAMPUSFLOW_DB_PATH=/data/campusflow.db`.

### 3. Option B: Deploy on an Ubuntu VPS (Systemd + Nginx)
```bash
git clone https://github.com/ompatil0007/CampusFlow.git
cd CampusFlow/backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
CAMPUSFLOW_JWT_SECRET="your-strong-secret" .venv/bin/uvicorn main:app --host 127.0.0.1 --port 8080
```
Put **Nginx** (with Let's Encrypt HTTPS via `certbot`) in front of `127.0.0.1:8080` and run Uvicorn as a `systemd` service.

### 4. Point the Android App to Your Hosted Server
Update `BASE_URL` in `app/build.gradle.kts`:
```kotlin
buildConfigField("String", "BASE_URL", "\"https://your-campusflow-domain.com/\"")
```
Then build a release or debug APK (`.\gradlew.bat assembleRelease` or `assembleDebug`).

---

## 🔐 Security (Dec 2026 hardening)

RBAC on every write endpoint, ownership checks, PBKDF2 passwords (legacy hashes migrated on login), hashed single-use OTP, auth rate limiting, restricted CORS, security headers, EncryptedSharedPreferences, no BODY logging in release, cleartext off (loopback dev only), R8/minify, backup excluded. Production requires `CAMPUSFLOW_ENV=production` + `CAMPUSFLOW_JWT_SECRET` (see `backend/.env.example`). Tests: `cd backend && python test_api.py` → `ALL_TESTS_PASSED` (8-role login, RBAC/OTP/ownership attacks, agent).

---

## 🎨 Design & Intelligent UX (Dec 2026 redesign)

Material 3 design system — indigo/teal/amber tokens (`values/colors.xml` + `values-night/` for **system dark mode**), 12/20/28dp shape scale, themed cards/buttons/inputs, gradient hero. Home is now a **today timeline**: time-aware greeting, plain-language insights, today's lectures, and an **Ask CampusFlow** agent entry — all fed by one role-aware backend call, `GET /ux/home` (next lecture, attendance risk vs 75%, assignments due, open stores, latest notices, quick actions per role). Friendly empty states everywhere, 48dp touch targets, accessible card labels.

> 📸 Screenshots: capture Home (light + dark), Ask CampusFlow, and Login from Android Studio/device and drop them in `docs/screenshots/` — placeholders pending a device run.

---

## 🏫 ERP Modules (17)

Production-grade, declarative ERP engine (`backend/erp_modules.py`): every module gets validated CRUD, workflow statuses, RBAC + student ownership scoping, search/pagination, soft delete, audit log and summary endpoints, plus an Android ERP hub tile with generated forms — no copy-pasted endpoint code.

**Modules:** Academics · Accounts · Assignment · Certificate · Event · Examination · Feedback · Grievance · Hostel · My Time Table · No Dues · PTG · Project Monitoring · Quiz · Registration · Resource Sharing · Transport — with multi-token **Search Module** (title-ranked, matches fields/statuses).

Tests: `cd backend && python test_erp.py` → `ERP_TESTS_PASSED 17`.
