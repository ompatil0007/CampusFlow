# Project Report: CampusFlow — Integrated College Management Android Application

**Repository:** `GuruDev1736/College_App_android`  
**Application Name:** CampusFlow (`com.taskease.collegeapp`)  
**Primary Author:** Guruprasad  
**Development Timeline:** 19 December 2024 – 04 November 2025 (42 Git Commits)  
**Target Institution Backend:** `https://gp-gondia-poly.up.railway.app/`  

---

## 1. Abstract

**CampusFlow** is a role-based Android application designed to digitize and unify day-to-day academic, administrative, and campus operations within a single mobile platform. Built in Kotlin using Android ViewBinding, Retrofit, and Firebase services, the application connects eight distinct campus stakeholders—**Super Admin, Principal, Faculty, Student, Office Staff, Librarian, Co-operative Store Manager, and Hostel Warden**—to a centralized RESTful backend.

Through dedicated role-specific dashboards, CampusFlow streamlines attendance tracking, assignment distribution, notes and spreadsheet sharing, timetable and exam scheduling, workload reporting, library and co-operative store status/inventory, hostel admissions and billing, bonafide certificate requests, office budget management, and campus lost-and-found reporting. Real-time push notifications via Firebase Cloud Messaging (FCM) and media storage via Firebase Storage ensure timely communication across the institution.

---

## 2. Problem Statement & Objectives

### 2.1 Problem Statement
Traditional college operations rely on fragmented channels—paper registers for attendance and hostel logs, physical notice boards for circulars, manual bonafide applications, and disconnected spreadsheets for faculty workload and office budgets. This leads to delayed communication, data duplication, lack of transparency for students and administration, and high administrative overhead.

### 2.2 Objectives
- **Unified Role-Based Access:** Provide a single Android app that dynamically renders tailored dashboards and permissions based on the authenticated user's role.
- **Academic Digitization:** Enable faculty to publish assignments, notes, spreadsheets, notices, attendance, and workload reports, while allowing students to access them in real time.
- **Administrative & Facility Management:** Digitize library book catalogs, co-operative store stock, hostel admissions/mess/maintenance/penalties, office budgets, and bonafide certificate workflows.
- **Real-Time Alerts & Security:** Deliver push notifications via FCM and secure password recovery using email OTP verification.

---

## 3. System Architecture & Technology Stack

### 3.1 Core Technology Stack (CampusFlow `app/` Module)
| Layer | Technology / Library | Version / Details |
| :--- | :--- | :--- |
| **Language** | Kotlin | `1.9.24` (JVM Target `11`) |
| **Build System** | Android Gradle Plugin (AGP) | `8.8.1` |
| **Android SDK** | Compile / Target / Min SDK | `compileSdk 35`, `targetSdk 34`, `minSdk 27` |
| **UI Framework** | Android XML Views + ViewBinding | Material `1.12.0`, ConstraintLayout `2.2.0`, ViewPager2 `1.1.0` |
| **Architecture** | Activity/Fragment + Navigation Component | `navigation-fragment-ktx:2.8.5`, `lifecycle-viewmodel-ktx:2.8.7` |
| **Networking** | Retrofit + Gson + OkHttp Logging | `retrofit:2.11.0`, `converter-gson:2.11.0`, `logging-interceptor:5.0.0-alpha.11` |
| **Cloud & Push** | Firebase Messaging & Storage | `firebase-bom:33.7.0`, `firebase-messaging:24.1.0`, `firebase-storage:21.0.1` |
| **Media & UX** | Glide, Lottie, CircleImageView, OtpView, PermissionX | `glide:4.16.0`, `lottie:6.3.0`, `circleimageview:3.1.0`, `OtpView:v1.1.2-ktx`, `permissionx:1.8.1` |
| **Local Persistence** | `SharedPreferences` (`SharedPreferencesManager`) | Stores auth `TOKEN`, `ROLE`, and user session details |

### 3.2 High-Level Architecture

```mermaid
flowchart TB
    User["Campus User (8 Roles)"] --> Auth["Auth Module (Login / Register / OTP Reset)"]
    Auth --> Prefs["SharedPreferencesManager (JWT Token & Role)"]
    Prefs --> Home["HomeActivity & HomeFragment (Role Router)"]

    Home --> SuperAdmin["Super Admin"]
    Home --> Principal["Principal"]
    Home --> Faculty["Faculty"]
    Home --> Student["Student"]
    Home --> Office["Office"]
    Home --> Lib["Library"]
    Home --> Coop["Co-operative Store"]
    Home --> Warden["Hostel Warden"]

    SuperAdmin & Principal & Faculty & Student & Office & Lib & Coop & Warden --> API["RetrofitInstance + OkHttpClient"]
    API --> Backend["REST API (gp-gondia-poly.up.railway.app)"]
    Home --> FCM["MyFirebaseMessagingService + NotificationHelper"]
    Faculty & SuperAdmin & Student --> FStorage["Firebase Storage (Files / Images)"]
```

### 3.3 Codebase Scale (at Peak of `app/` in Commit `3b18977`)
- **Total files in `app/src/main`:** `312`
- **Activity & Auth Kotlin classes:** `70`
- **RecyclerView Adapters:** `18`
- **Request Models:** `16`
- **Response Models:** `32`
- **XML Layout Resources:** `85`
- **Manifest Permissions:** `INTERNET`, `ACCESS_NETWORK_STATE`, `WAKE_LOCK`, `POST_NOTIFICATIONS`

---

## 4. User Roles & Access Control Matrix

In `HomeFragment.kt`, the dashboard dynamically constructs a 2-column `GridLayoutManager` menu based on the `ROLE` stored in `SharedPreferencesManager`:

| Role Identifier | Stakeholder | Dashboard Capabilities |
| :--- | :--- | :--- |
| `ROLE_SUPER_ADMIN` | System Administrator | Create/View Users, Manage Stores, Create/View Time Tables, Add/Delete Banners, Academic Years, Departments & Batches |
| `ROLE_PRINCIPLE` | College Principal | View Faculty Workload Reports, View Attendance Reports, Post Principal Notices, Create/View Deadlines |
| `ROLE_FACULTY` | Teaching Faculty | Add/View Spreadsheets, Assignments, Notices, Workload Reports, Attendance (Student/Teacher), and Notes |
| `ROLE_STUDENT` | Student | View Assignments, Notes, Spreadsheets, Attendance, Exam Schedule, Results; Access Library, Co-operative Store, Hostel Menus/Admission/Attendance/Penalty, Bonafide Requests, Lost & Found Reports |
| `ROLE_OFFICE` | Administrative Office | Manage & View Budgets, View Deadlines, Manage & Approve/Delete Bonafide Requests |
| `ROLE_LIB` | Librarian | Toggle Library Open/Close status, Add & View Books |
| `ROLE_COOPERATIVE` | Co-operative Store Manager | Toggle Godown Open/Close status, Add & View Stocks |
| `ROLE_WARDEN` | Hostel Warden | Toggle Hostel Admission status, Approve/Reject Hostel Admissions, Upload Penalties, Mess Bills, Maintenance, and Hostel Attendance |

---

## 5. Chronological Development Timeline

The repository `GuruDev1736/College_App_android` evolved across **8 chronological phases** from December 2024 to November 2025:

### Phase 1: Project Initialization & Faculty Foundation (19 Dec – 22 Dec 2024)
- **`7c4b1a5` (2024-12-19):** *Initial commit* — Set up Android Studio project (`com.taskease.collegeapp`), Gradle wrapper, `MainActivity`, Material themes, and launcher icons.
- **`7711dd2` (2024-12-19):** *Remmaing the faculty module* — Added `HomeActivity`, `HomeFragment`, `GalleryFragment`, `SlideshowFragment`, `BannerAdapter`, `DashboardAdapter`, `LoginActivity`, `RegisterActivity`, `SharedPreferencesManager`, `CustomProgressDialog`, `RetrofitInstance`, `ApiInterface`, and initial `NoticeActivity` / `SpreadSheetActivity`.
- **`5beb6ab` (2024-12-20):** *Also done with the Notification* — Integrated Firebase Cloud Messaging (`MyFirebaseMessagingService`, `NotificationHelper`) and `AddNoticeActivity`.
- **`447794f` (2024-12-20):** *Done with the show spread sheet* — Implemented `ShowSpreadSheetActivity` and `OpenSpreadSheetActivity` for viewing institutional spreadsheets.
- **`70497d4` (2024-12-22):** *Done with the assignment work* — Added `AddAssignmentActivity` and `ShowAssignmentActivity` for faculty assignment management.
- **`001d61f` (2024-12-22):** *Done with the facyulty module* — Completed the core faculty module with attendance (`AddAttendanceActivity`, `ShowAttendanceActivity`, `StudentFragment`, `TeacherFragment`, `MyFragmentAdapter`) and workload reporting (`AddWorkLoadReport`, `ShowWorkLoadActivity`).

### Phase 2: Principal & Office Modules (23 Dec – 25 Dec 2024)
- **`3a60d9d` (2024-12-23):** *Done with the principle module* — Implemented Principal oversight screens: `ShowAttendanceReportActivity`, `ShowWorkLoadReportActivity`, and `AddPrincipleNotice`.
- **`c99754e` (2024-12-23):** *Remmaing the office and principle module* — Started Office module (`AddBudgetActivity`, `ShowBudgetActivity`) and Principal deadlines (`AddDeadlineActivity`, `ShowDeadlineActivity`).
- **`556eb74` (2024-12-25):** *remmaining the deadline* — Incremental work on deadline models and UI.
- **`ac01107` (2024-12-25):** *done with the principle deadline* — Finalized Principal deadline creation and listing.

### Phase 3: Library & Co-operative Store Modules (25 Dec 2024 – 03 Jan 2025)
- **`f85e79d` (2024-12-25):** *Remmaing lib* — Initialized Library module structure.
- **`0256c21` (2025-01-01) & `d48dc25` (2025-01-02):** *Done with the library* — Implemented `AddBooksActivity`, `ShowBookActivity`, and live Library Open/Close status toggling (`getStatus` / `toggleStatus` for `LIB`).
- **`cbd77c9` (2025-01-02) & `bae99a2` (2025-01-03):** *Add Stock is remmainng* → *Done with the add Stock* — Implemented Co-operative Store `AddStockActivity`, `ShowStocksActivity`, and Godown Open/Close status toggling (`GODOWN`).

### Phase 4: Hostel, User Management & Super Admin Setup (04 Jan – 15 Jan 2025)
- **`dab74ee` (2025-01-04):** *Hostel admission is remmaining* — Began Hostel Warden workflows.
- **`90deccf` (2025-01-06):** *Done with adding the student into the database* — Added student creation (`CreateStudentRequestModel` / `CreateStudentResponseModel`).
- **`544a3c3` (2025-01-06), `3d5b929` (2025-01-08), `07c8d55` (2025-01-08):** Added Super Admin user management (`ShowUsersActivity`, role-based filtering, year assignment, and user creation logic).
- **`98ed3e6` (2025-01-10):** *Done with the Store Module and remmaing the exam and time table* — Completed `CreateStoreActivity` / `ShowAllStoreActivity` and started timetable/exam scheduling.
- **`8681b14` (2025-01-13):** *Done with the banner and remmaing the Deparment and all* — Implemented `AddbannerActivity` with auto-sliding `BannerAdapter` on the home screen.
- **`6bac81a` (2025-01-15) & `b43ba27` (2025-01-15):** *Remmaing the Add deparment and add batch* → *Done with the admin* — Completed `AddDepartmentActivity`, `AddBatchActivity`, `AddYearActvitiy`, and `CreateTimeTableActivity` / `ShowTimeTablesActivity`.

### Phase 5: Lost & Found, Hostel Admissions & Student Portal (15 Jan – 21 Jan 2025)
- **`d93a153` (2025-01-15) & `96c9e65` (2025-01-18):** *Lost Report is pending* → *Complete With the Lost report* — Implemented `CreateReportActivity`, `ShowReportActivity`, and `ShowReportHistoryActivity` for student Lost & Found items.
- **`79191f8` (2025-01-20):** *Done with the add admission module* — Implemented student hostel admission application (`AddAdmissionActivity`) and warden review (`ShowAdmissionActivity` with approve/reject endpoints).
- **`5496d34` (2025-01-21) & `ab0d349` (2025-01-21):** *Donw with the hostel Module* — Completed warden uploads (`UploadHostelAttendanceActivity`, `UploadMaintainanceActivity`, `UploadMessBillActivity`, `UploadPenaltyActivity`) and student hostel views (`ShowHostelMenusActivity`, `ShowHostelAttendanceActivity`, `ShowPenaltyActivity`).

### Phase 6: Bonafide Certificates, OTP Recovery & Full Feature Completion (27 Jan – 09 Feb 2025)
- **`c5c243b` (2025-01-27):** *Remmaing with the bonafide and Profile and Forgot password* — Began Bonafide workflow and OTP-based password reset.
- **`bdef502` (2025-01-28):** *Done wiitht the bonafide* — Completed `ShowBonafideActivity` and student/office bonafide request APIs.
- **`48ef0cb` (2025-01-31) & `8a48ccf` (2025-02-09):** *Done with all the project* — Integrated all student academic views (`GetAllAssignmentActivity`, `GetAllAttendanceActivity`, `GetAllExamScheduleActivity`, `GetAllSpreadSheetActivity`, `LibraryActivity`, `StockActivity`, `ResultActivity`) along with `SendOTPActivity` and `ValidateOTPActivity`.

### Phase 7: Post-Completion Updates, Production URL & Notes/Spreadsheets (26 Feb – 20 Apr 2025)
- **`4baea32` (2025-02-26):** *Added the found Scnerio* — Extended Lost & Found reporting to support `LOST` and `FOUND` item statuses.
- **`a8b3dfa` (2025-03-21):** *Added the Prod URl* — Configured `RetrofitInstance` to point to the production Railway backend (`https://gp-gondia-poly.up.railway.app/`).
- **`021e6b5` (2025-04-17) & `8d3b8dd` (2025-04-17):** *Done with the changes* / *Added the ablout us* — Added About Us, Website, Features, and Privacy Policy navigation items.
- **`bd23897` (2025-04-20) & `3b18977` (2025-04-20):** *Added the notes and spread sheet* / *Added the spread sheet* — Added `AddNotesActivity`, `ShowNotesActivity`, and `GetAllNotesActivity` for faculty and students, marking the final state of the `app/` CampusFlow codebase.

### Phase 8: Repository Restructuring & Subsequent Android/KMP Projects (15 Aug – 04 Nov 2025)
- **`e9fb4ca` (2025-08-15):** *Initial project setup with main activity, splash screen, and theme configuration* — Restructured the repository root: removed the `app/` directory from `HEAD` (remaining accessible in git history at `3b18977`) and added `CallingApp`, `Gamopedia`, `NewsAppJetpackCompose`, and `StudySmartAndroidApp`.
- **`5a51b4c` (2025-11-04) & `a14cbe1` (2025-11-04):** *Add initial implementation of login functionality and UI components* — Added `COSApp` (`com.geniuskods.cosapp`) with Jetpack Compose login UI, ViewModel, Repository, and Retrofit client, plus additional `StudySmartAndroidApp` domain/presentation components.

---

## 6. Key Functional Modules & REST API Endpoints

Defined in `app/src/main/java/com/taskease/collegeapp/Retrofit/ApiInterface.kt` (at commit `3b18977`), the app communicates with the backend using Bearer token authorization:

- **Authentication & Recovery:** `POST auth/login`, `POST auth/send-otp`, `POST auth/validate-otp`, `PUT auth/changePassword`
- **Academic Structure (Super Admin):** `POST year/create`, `DELETE year/{id}`, `POST department/create`, `DELETE department/{id}`, `POST batch/create/{departmentId}`, `DELETE batch/{batchId}`
- **Timetables & Banners:** `GET banner/`, `POST banner/create`, `DELETE banner/{id}`, `POST timetable/create`, `PUT timetable/update/{id}`, `DELETE timetable/{id}`, `GET timetable/details`
- **Spreadsheets:** `GET spreadsheet/`, `GET spreadsheet/user`, `POST spreadsheet/create/{departmentId}/{userId}`, `PUT spreadsheet/update/{sheetId}`
- **Campus Facilities Status:** Live status check & toggle endpoints for `LIB`, `GODOWN`, and `HOSTEL`
- **Hostel Admissions:** `POST admission/{studentId}`, `GET admission/`, `PUT admission/approve/{id}`, `PUT admission/reject/{id}`
- **Bonafide Certificates:** `GET bonafide/`, `GET bonafide/student/{studentId}`, `POST bonafide/create/{studentId}`, `DELETE bonafide/{id}`
- **Lost & Found Reports:** `GET report/`, `GET report/student/{studentId}`, `POST report/create/{studentId}`, `PUT report/update/{reportId}`, `DELETE report/{reportId}`

---

## 7. Current Workspace Snapshot (`HEAD` at `a14cbe1`)

While the full CampusFlow (`com.taskease.collegeapp`) source code resides in git history up to commit `3b18977`, the current `HEAD` working directory contains five separate Android / Kotlin Multiplatform subprojects:

| Folder | Package / Namespace | Tech Stack | Purpose / Status |
| :--- | :--- | :--- | :--- |
| `CallingApp` | `com.guruprasad.callingapp` | Kotlin (BroadcastReceiver / PhoneStateListener) | Outgoing call receiver and phone state listener (`MyPhoneStateListener.kt`, `OutgoingCallReceiver.kt`) |
| `COSApp` | `com.geniuskods.cosapp` | Jetpack Compose, MVVM, Retrofit (`compileSdk 36`, `minSdk 24`) | Login flow connected to `https://cos.revupbikes.com/` with `LoginViewModel`, `AuthRepository`, and `AuthApiService` |
| `Gamopedia` | `com.quickhire.gamopedia` | Kotlin Multiplatform (Compose + Voyager) | Splash screen (`SplashScreenVoyager`, `SplashViewModel`) and `MainScreen` scaffold |
| `NewsAppJetpackCompose` | — | Android Resources | Initial splash screen and logo resource scaffold |
| `StudySmartAndroidApp` | `com.guruprasad.studysmartandroidapp` | Jetpack Compose (`compileSdk 36`, `minSdk 24`) | Study tracker UI with `Subject` & `Task` domain models and `CountCard`, `SubjectCard`, `TaskCheckBox`, `TaskList` components |

> **Note for Building/Inspecting Original CampusFlow:** To view or build the original `com.taskease.collegeapp` Android project files directly on disk, you can inspect or check out commit `3b18977` (e.g., `git checkout 3b18977` or `git show 3b18977:<path>`).

---

## 8. Conclusion & Future Scope

### 8.1 Conclusion
**CampusFlow** successfully demonstrates an end-to-end, multi-role institutional management system on Android. Over a 4-month primary build cycle (December 2024 – April 2025), the project grew from a basic skeleton into a 70-activity application covering academics, administration, library, co-operative store, hostel, and student services—backed by a live cloud API and Firebase push notifications.

### 8.2 Future Scope
1. **Jetpack Compose Migration:** Modernize the XML/ViewBinding UI of CampusFlow to Jetpack Compose (consistent with the newer `COSApp` and `StudySmartAndroidApp` modules in `HEAD`).
2. **Offline-First Caching:** Introduce Room database caching so students and faculty can view downloaded timetables, notes, and attendance offline.
3. **Automated Testing:** Expand unit and instrumented UI test coverage beyond the default template tests (`ExampleUnitTest` / `ExampleInstrumentedTest`).
4. **Role & Token Refresh Security:** Add OkHttp `Authenticator` for automatic JWT refresh and encrypted `EncryptedSharedPreferences` for token storage.
