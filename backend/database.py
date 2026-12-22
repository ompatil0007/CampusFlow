import hashlib
import hmac
import secrets
import os
import sqlite3
import time
from pathlib import Path

DB_PATH = Path(os.environ.get("CAMPUSFLOW_DB_PATH", Path(__file__).parent / "campusflow.db"))


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310_000)
    return f"pbkdf2_sha256$310000${salt.hex()}${dk.hex()}"

def verify_password(password: str, stored: str) -> bool:
    if stored.startswith("pbkdf2_sha256$"):
        try:
            _, iters, salt_hex, hash_hex = stored.split("$")
            dk = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), int(iters))
            return hmac.compare_digest(dk.hex(), hash_hex)
        except Exception:
            return False
    # Legacy unsalted SHA-256 (migrated on next successful login)
    return hmac.compare_digest(hashlib.sha256(password.encode()).hexdigest(), stored)


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS roles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roleName TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS departments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            description TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS batches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            batchName TEXT NOT NULL,
            batchDescription TEXT NOT NULL,
            departmentId INTEGER NOT NULL REFERENCES departments(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            fullName TEXT NOT NULL,
            phoneNo TEXT NOT NULL DEFAULT '',
            address TEXT NOT NULL DEFAULT '',
            profile_pic TEXT NOT NULL DEFAULT '',
            designation TEXT NOT NULL DEFAULT '',
            roleName TEXT NOT NULL,
            departmentId INTEGER DEFAULT 0,
            yearId INTEGER DEFAULT 0,
            batchId INTEGER DEFAULT 0,
            enrollment TEXT NOT NULL DEFAULT '',
            hostelAllowance INTEGER NOT NULL DEFAULT 0,
            completeProfile INTEGER NOT NULL DEFAULT 1,
            enabled INTEGER NOT NULL DEFAULT 1,
            joinDate INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS banners (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            imageLink TEXT NOT NULL,
            creationDate INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS spreadsheets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            category TEXT NOT NULL,
            link TEXT NOT NULL DEFAULT '',
            imageLink TEXT NOT NULL DEFAULT '',
            departmentId INTEGER NOT NULL DEFAULT 0,
            userId INTEGER NOT NULL DEFAULT 0,
            creationDate INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS deadlines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            startDate TEXT NOT NULL,
            endDate TEXT NOT NULL,
            userId INTEGER NOT NULL,
            createdDate INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            publisher TEXT NOT NULL,
            description TEXT NOT NULL,
            bookLink TEXT NOT NULL DEFAULT '',
            userId INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS stores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL UNIQUE,
            status INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS stocks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            price TEXT NOT NULL,
            status INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS timetables (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            category TEXT NOT NULL,
            downloadUrl TEXT NOT NULL DEFAULT '',
            yearId INTEGER NOT NULL DEFAULT 0,
            departmentId INTEGER NOT NULL DEFAULT 0,
            batchId INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            link TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'LOST',
            studentId INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS admissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            studentId INTEGER NOT NULL,
            studentName TEXT NOT NULL,
            studentPhoneNo TEXT NOT NULL,
            parentPhoneNo TEXT NOT NULL,
            address TEXT NOT NULL,
            department TEXT NOT NULL,
            year TEXT NOT NULL,
            schoolPercentage TEXT NOT NULL,
            diplomaPercentage TEXT NOT NULL,
            aadharLink TEXT NOT NULL DEFAULT '',
            enabled INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS bonafides (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            studentId INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS otps (
            email TEXT PRIMARY KEY,
            otp TEXT NOT NULL,
            expiresAt INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS subjects (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, code TEXT DEFAULT '', departmentId INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS lecture_slots (id INTEGER PRIMARY KEY AUTOINCREMENT, subjectId INTEGER NOT NULL REFERENCES subjects(id), facultyId INTEGER DEFAULT 0, departmentId INTEGER DEFAULT 0, yearId INTEGER DEFAULT 0, batchId INTEGER DEFAULT 0, dayOfWeek INTEGER NOT NULL CHECK(dayOfWeek BETWEEN 0 AND 6), startTime TEXT NOT NULL, endTime TEXT NOT NULL, room TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS attendance_records (id INTEGER PRIMARY KEY AUTOINCREMENT, studentId INTEGER NOT NULL, subjectId INTEGER NOT NULL, present INTEGER NOT NULL DEFAULT 0, total INTEGER NOT NULL DEFAULT 0, UNIQUE(studentId, subjectId));
        CREATE TABLE IF NOT EXISTS assignments (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, description TEXT DEFAULT '', subjectId INTEGER DEFAULT 0, departmentId INTEGER DEFAULT 0, dueDate TEXT NOT NULL, createdBy INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS device_tokens (userId INTEGER PRIMARY KEY, token TEXT NOT NULL, updatedAt INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS audit_log (id INTEGER PRIMARY KEY AUTOINCREMENT, userId INTEGER, action TEXT, detail TEXT, createdAt INTEGER);
        CREATE TABLE IF NOT EXISTS erp_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            module TEXT NOT NULL,
            ownerId INTEGER NOT NULL,
            title TEXT NOT NULL,
            status TEXT NOT NULL,
            data TEXT NOT NULL DEFAULT '{}',
            createdBy INTEGER NOT NULL,
            createdAt INTEGER NOT NULL,
            updatedAt INTEGER NOT NULL,
            deletedAt INTEGER
        );
        CREATE INDEX IF NOT EXISTS idx_erp_module_owner ON erp_records(module, ownerId, deletedAt);
        CREATE INDEX IF NOT EXISTS idx_erp_module_status ON erp_records(module, status, deletedAt);
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            createdAt INTEGER NOT NULL
        );
        """
    )
    conn.commit()
    seed_data(conn)
    if conn.execute("SELECT COUNT(*) FROM subjects").fetchone()[0] == 0:
        conn.executemany("INSERT INTO subjects (name, code, departmentId) VALUES (?,?,1)",
            [("DBMS","CO501"),("Operating Systems","CO502"),("Android Development","CO503")])
        conn.executemany("INSERT INTO lecture_slots (subjectId,facultyId,departmentId,yearId,batchId,dayOfWeek,startTime,endTime,room) VALUES (?,3,1,3,1,?,?,?,?)",
            [(1,0,"09:00","10:00","CR-12"),(2,0,"10:00","11:00","CR-12"),(3,1,"09:00","11:00","Lab 2"),(1,2,"11:00","12:00","CR-12")])
        conn.executemany("INSERT INTO attendance_records (studentId,subjectId,present,total) VALUES (4,?,?,?)",
            [(1,36,48),(2,30,44),(3,28,32)])
        conn.execute("INSERT INTO assignments (title,description,subjectId,departmentId,dueDate,createdBy) VALUES ('DBMS Normalization','Submit BCNF exercises',1,1,date('now','+3 days'),3)")
        conn.commit()
    conn.close()


def seed_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    existing_roles = cur.execute("SELECT COUNT(*) FROM roles").fetchone()[0]
    if existing_roles > 0:
        return

    now_ms = int(time.time() * 1000)
    demo_pw = hash_password("Pass@123")

    roles = [
        "ROLE_SUPER_ADMIN",
        "ROLE_PRINCIPLE",
        "ROLE_FACULTY",
        "ROLE_STUDENT",
        "ROLE_OFFICE",
        "ROLE_LIB",
        "ROLE_COOPERATIVE",
        "ROLE_WARDEN",
    ]
    cur.executemany("INSERT INTO roles (roleName) VALUES (?)", [(r,) for r in roles])

    depts = [
        ("Computer Engineering", "Department of Computer Science & Engineering"),
        ("Mechanical Engineering", "Department of Mechanical Engineering"),
        ("Civil Engineering", "Department of Civil Engineering"),
    ]
    cur.executemany("INSERT INTO departments (name, description) VALUES (?, ?)", depts)

    years = [("First Year",), ("Second Year",), ("Third Year",)]
    cur.executemany("INSERT INTO years (year) VALUES (?)", years)

    batches = [
        ("CO-A", "Computer Engineering Batch A", 1),
        ("CO-B", "Computer Engineering Batch B", 1),
        ("ME-A", "Mechanical Engineering Batch A", 2),
        ("CE-A", "Civil Engineering Batch A", 3),
    ]
    cur.executemany(
        "INSERT INTO batches (batchName, batchDescription, departmentId) VALUES (?, ?, ?)",
        batches,
    )

    users = [
        ("admin@campusflow.edu", demo_pw, "Dr. Rajesh Verma", "9876543201", "Admin Block, Campus", "", "Super Admin", "ROLE_SUPER_ADMIN", 1, 1, 1, "", 0, 1, 1, now_ms),
        ("principal@campusflow.edu", demo_pw, "Prof. Sunita Deshmukh", "9876543202", "Principal Quarters", "", "Principal", "ROLE_PRINCIPLE", 1, 1, 1, "", 0, 1, 1, now_ms),
        ("faculty@campusflow.edu", demo_pw, "Prof. Amit Kulkarni", "9876543203", "Faculty Quarters", "", "Senior Lecturer", "ROLE_FACULTY", 1, 1, 1, "", 0, 1, 1, now_ms),
        ("student@campusflow.edu", demo_pw, "Aarav Sharma", "9876543204", "Boys Hostel Room 104", "", "Student", "ROLE_STUDENT", 1, 3, 1, "2024CO101", 1, 1, 1, now_ms),
        ("office@campusflow.edu", demo_pw, "Meena Joshi", "9876543205", "Admin Office", "", "Office Superintendent", "ROLE_OFFICE", 1, 1, 1, "", 0, 1, 1, now_ms),
        ("librarian@campusflow.edu", demo_pw, "Suresh Patil", "9876543206", "Central Library", "", "Head Librarian", "ROLE_LIB", 1, 1, 1, "", 0, 1, 1, now_ms),
        ("store@campusflow.edu", demo_pw, "Kavita Nair", "9876543207", "Co-op Store", "", "Store Manager", "ROLE_COOPERATIVE", 1, 1, 1, "", 0, 1, 1, now_ms),
        ("warden@campusflow.edu", demo_pw, "Ramesh Tiwari", "9876543208", "Hostel Block A", "", "Hostel Warden", "ROLE_WARDEN", 1, 1, 1, "", 0, 1, 1, now_ms),
    ]
    cur.executemany(
        """
        INSERT INTO users (
            email, password, fullName, phoneNo, address, profile_pic, designation,
            roleName, departmentId, yearId, batchId, enrollment, hostelAllowance,
            completeProfile, enabled, joinDate
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        users,
    )

    banners = [
        ("Welcome to CampusFlow", "https://picsum.photos/seed/campus1/800/400", now_ms),
        ("Annual TechFest 2026", "https://picsum.photos/seed/campus2/800/400", now_ms),
    ]
    cur.executemany(
        "INSERT INTO banners (title, imageLink, creationDate) VALUES (?, ?, ?)",
        banners,
    )

    spreadsheets = [
        ("Android Lab Assignment 1", "Build a Kotlin RecyclerView app", "ASSIGNMENT", "https://example.com/assignment1.pdf", "", 1, 3, now_ms),
        ("DBMS Unit 3 Notes", "Normalization & SQL Joins", "NOTES", "https://example.com/dbms-notes.pdf", "", 1, 3, now_ms),
        ("Semester Attendance Sheet", "TY-CO Attendance Record", "ATTENDANCE", "https://example.com/attendance.xlsx", "", 1, 3, now_ms),
        ("Internal Assessment Notice", "Unit test schedule starts Monday", "NOTICE", "https://example.com/notice.pdf", "", 1, 3, now_ms),
        ("Weekly Faculty Workload", "18 hrs lectures + 6 hrs practicals", "WORKLOAD", "https://example.com/workload.xlsx", "", 1, 3, now_ms),
        ("Lab Equipment Budget", "Annual Computer Lab Upgrade", "BUDGET", "https://example.com/budget.xlsx", "", 0, 5, now_ms),
        ("TY-CO Marks Sheet", "Winter Semester Result Summary", "SPREADSHEET", "https://example.com/marks.xlsx", "", 1, 3, now_ms),
        ("Hostel Weekly Mess Menu", "Breakfast, Lunch & Dinner schedule", "HOSTEL_MENU", "https://example.com/mess-menu.pdf", "", 0, 8, now_ms),
        ("Hostel Attendance - Nov", "Monthly hostel roll call", "HOSTEL_ATTENDANCE", "https://example.com/hostel-att.xlsx", "", 0, 8, now_ms),
        ("Hostel Penalty Notice", "Late entry fine list", "PENALTY", "https://example.com/penalty.pdf", "", 0, 8, now_ms),
    ]
    cur.executemany(
        """
        INSERT INTO spreadsheets (title, description, category, link, imageLink, departmentId, userId, creationDate)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        spreadsheets,
    )

    cur.execute(
        "INSERT INTO deadlines (title, description, startDate, endDate, userId, createdDate) VALUES (?, ?, ?, ?, ?, ?)",
        ("Project Synopsis Submission", "Submit final year project synopsis to HOD", "2026-12-10", "2026-12-20", 2, now_ms),
    )

    books = [
        ("Clean Code", "Robert C. Martin", "Prentice Hall", "A handbook of agile software craftsmanship", "https://example.com/clean-code.pdf", 6),
        ("Operating System Concepts", "Silberschatz", "Wiley", "Core OS theory and scheduling", "https://example.com/os-concepts.pdf", 6),
    ]
    cur.executemany(
        "INSERT INTO books (title, author, publisher, description, bookLink, userId) VALUES (?, ?, ?, ?, ?, ?)",
        books,
    )

    stores = [("LIB", 1), ("GODOWN", 1), ("HOSTEL", 1)]
    cur.executemany("INSERT INTO stores (category, status) VALUES (?, ?)", stores)

    stocks = [
        ("A4 Practical Record Book", "200 pages ruled/unruled lab journal", "65", 1),
        ("Scientific Calculator fx-991EX", "Approved for polytechnic exams", "1150", 1),
    ]
    cur.executemany(
        "INSERT INTO stocks (title, description, price, status) VALUES (?, ?, ?, ?)",
        stocks,
    )

    timetables = [
        ("TY-CO Regular Timetable", "Monday to Saturday class schedule", "REGULAR", "https://example.com/regular-tt.pdf", 3, 1, 1),
        ("Winter Exam Schedule", "End-semester theory exam timetable", "EXAM", "https://example.com/exam-tt.pdf", 3, 1, 1),
    ]
    cur.executemany(
        "INSERT INTO timetables (title, description, category, downloadUrl, yearId, departmentId, batchId) VALUES (?, ?, ?, ?, ?, ?, ?)",
        timetables,
    )

    cur.execute(
        "INSERT INTO reports (title, description, link, status, studentId) VALUES (?, ?, ?, ?, ?)",
        ("Blue Water Bottle", "Left near Computer Lab 2", "https://picsum.photos/seed/bottle/400/300", "LOST", 4),
    )

    cur.execute(
        """
        INSERT INTO admissions (studentId, studentName, studentPhoneNo, parentPhoneNo, address, department, year, schoolPercentage, diplomaPercentage, aadharLink, enabled)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (4, "Aarav Sharma", "9876543204", "9876500001", "Nagpur, MH", "Computer Engineering", "Third Year", "88.4%", "85.2%", "https://example.com/aadhar.pdf", 1),
    )

    cur.execute(
        "INSERT INTO bonafides (title, description, studentId) VALUES (?, ?, ?)",
        ("Scholarship Bonafide Request", "Required for MahaDBT scholarship renewal", 4),
    )

    conn.commit()
