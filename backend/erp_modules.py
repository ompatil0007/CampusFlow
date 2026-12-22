"""CampusFlow ERP module registry.

Each module is an original, declarative definition: fields, workflow
statuses and role-based access. The generic engine in main.py turns a
definition into validated CRUD + search + summary endpoints, so adding a
module never means copy-pasting endpoint code. Modules are appended one
commit at a time (see git history).
"""

SUPER = "ROLE_SUPER_ADMIN"; PRINCIPAL = "ROLE_PRINCIPLE"; FACULTY = "ROLE_FACULTY"
STUDENT = "ROLE_STUDENT"; OFFICE = "ROLE_OFFICE"; LIB = "ROLE_LIB"
COOP = "ROLE_COOPERATIVE"; WARDEN = "ROLE_WARDEN"
ALL = [SUPER, PRINCIPAL, FACULTY, STUDENT, OFFICE, LIB, COOP, WARDEN]
STAFF = [SUPER, PRINCIPAL, FACULTY, OFFICE, LIB, COOP, WARDEN]


def _f(name, label, type="text", required=False, options=None):
    return {"name": name, "label": label, "type": type, "required": required,
            **({"options": options} if options else {})}


def _m(key, title, icon, description, fields, statuses, read, write,
       owner_scoped=True, student_create=False):
    return {"key": key, "title": title, "icon": icon, "description": description,
            "fields": fields, "statuses": statuses, "readRoles": read,
            "writeRoles": write, "ownerScoped": owner_scoped,
            "studentCreate": student_create}


MODULES: dict = {}

MODULES["academics"] = _m("academics", "Academics", "🎓", "Subjects, credits, semester progress and grades.", [_f('subject','Subject',required=True),_f('semester','Semester','select',True,['Sem 1','Sem 2','Sem 3','Sem 4','Sem 5','Sem 6','Sem 7','Sem 8']),_f('credits','Credits','number'),_f('grade','Grade')], ["ENROLLED","COMPLETED","DROPPED"], ALL, [SUPER,FACULTY,OFFICE], owner_scoped=True, student_create=False)

MODULES["accounts"] = _m("accounts", "Accounts", "🧾", "Fees, dues, receipts and payment status.", [_f('feeType','Fee type','select',True,['Tuition','Exam','Hostel','Transport','Other']),_f('amount','Amount (INR)','number',True),_f('paidAmount','Paid amount (INR)','number'),_f('dueDate','Due date','date')], ["PENDING","PARTIAL","PAID","OVERDUE"], [SUPER,PRINCIPAL,OFFICE,STUDENT], [SUPER,OFFICE], owner_scoped=True, student_create=False)

MODULES["assignment"] = _m("assignment", "Assignment", "📝", "Assignments with due dates, submission and grading status.", [_f('subject','Subject',required=True),_f('dueDate','Due date','date',True),_f('description','Description','textarea'),_f('link','Submission / brief link')], ["ASSIGNED","SUBMITTED","GRADED","OVERDUE"], ALL, [SUPER,FACULTY], owner_scoped=False, student_create=True)

MODULES["certificate"] = _m("certificate", "Certificate", "🏅", "Bonafide, character, migration and other certificate requests.", [_f('certType','Certificate type','select',True,['Bonafide','Character','Migration','Transfer','Other']),_f('purpose','Purpose','textarea',True),_f('issueDate','Issue date','date')], ["REQUESTED","APPROVED","ISSUED","REJECTED"], [SUPER,PRINCIPAL,OFFICE,STUDENT], [SUPER,OFFICE], owner_scoped=True, student_create=True)

MODULES["event"] = _m("event", "Event", "🎉", "College events, fests, workshops and registrations.", [_f('venue','Venue',required=True),_f('eventDate','Event date','date',True),_f('capacity','Capacity','number'),_f('description','Description','textarea')], ["DRAFT","PUBLISHED","COMPLETED","CANCELLED"], ALL, STAFF, owner_scoped=False, student_create=False)

MODULES["examination"] = _m("examination", "Examination", "🧪", "Exam schedule, hall tickets and result declaration status.", [_f('subject','Subject',required=True),_f('examDate','Exam date','date',True),_f('venue','Venue'),_f('maxMarks','Max marks','number')], ["SCHEDULED","COMPLETED","RESULT_DECLARED"], ALL, [SUPER,PRINCIPAL,FACULTY,OFFICE], owner_scoped=False, student_create=False)

MODULES["feedback"] = _m("feedback", "Feedback", "💬", "Student feedback on teaching, facilities and services.", [_f('category','Category','select',True,['Teaching','Facilities','Hostel','Transport','Other']),_f('rating','Rating (1-5)','number',True),_f('comment','Comment','textarea')], ["SUBMITTED","REVIEWED","ACTION_TAKEN"], [SUPER,PRINCIPAL,FACULTY,STUDENT], [SUPER,PRINCIPAL], owner_scoped=True, student_create=True)

MODULES["grievance"] = _m("grievance", "Grievance", "🛎️", "Raise and track grievances with priority and resolution.", [_f('category','Category','select',True,['Academic','Hostel','Fees','Transport','Other']),_f('priority','Priority','select',True,['Low','Medium','High']),_f('description','Description','textarea',True)], ["OPEN","IN_PROGRESS","RESOLVED","CLOSED"], [SUPER,PRINCIPAL,OFFICE,STUDENT], [SUPER,PRINCIPAL,OFFICE], owner_scoped=True, student_create=True)

MODULES["hostel"] = _m("hostel", "Hostel", "🏠", "Hostel allotment, rooms, mess and warden updates.", [_f('block','Block',required=True),_f('room','Room'),_f('note','Note','textarea')], ["APPLIED","ALLOTTED","VACATED"], [SUPER,PRINCIPAL,WARDEN,STUDENT], [SUPER,WARDEN], owner_scoped=True, student_create=True)

MODULES["my-timetable"] = _m("my-timetable", "My Time Table", "🗓️", "Personal weekly timetable: lectures, labs and rooms.", [_f('day','Day','select',True,['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday']),_f('subject','Subject',required=True),_f('startTime','Start time'),_f('endTime','End time'),_f('room','Room')], ["ACTIVE","ARCHIVED"], ALL, [SUPER,FACULTY], owner_scoped=False, student_create=True)

MODULES["no-dues"] = _m("no-dues", "No Dues", "✅", "Department-wise no-dues clearance tracking.", [_f('department','Department','select',True,['Library','Hostel','Accounts','Lab','Office','Sports']),_f('remarks','Remarks','textarea')], ["PENDING","CLEARED","BLOCKED"], [SUPER,PRINCIPAL,OFFICE,LIB,WARDEN,STUDENT], [SUPER,OFFICE,LIB,WARDEN], owner_scoped=True, student_create=True)

MODULES["ptg"] = _m("ptg", "PTG", "👨‍👩‍👧", "Parent-teacher guardian meetings and follow-ups.", [_f('guardianName','Guardian name',required=True),_f('meetingDate','Meeting date','date',True),_f('notes','Notes','textarea')], ["SCHEDULED","COMPLETED","FOLLOW_UP"], [SUPER,PRINCIPAL,FACULTY,STUDENT], [SUPER,FACULTY], owner_scoped=True, student_create=True)

MODULES["project-monitoring"] = _m("project-monitoring", "Project Monitoring", "🧭", "Project milestones, guide reviews and progress tracking.", [_f('projectTitle','Project title',required=True),_f('guide','Guide'),_f('milestone','Milestone'),_f('progress','Progress %','number'),_f('reviewDate','Review date','date')], ["PROPOSED","IN_PROGRESS","REVIEW","COMPLETED"], [SUPER,PRINCIPAL,FACULTY,STUDENT], [SUPER,FACULTY], owner_scoped=True, student_create=True)

MODULES["quiz"] = _m("quiz", "Quiz", "🧠", "Class quizzes, attempts, scores and review status.", [_f('subject','Subject',required=True),_f('quizDate','Quiz date','date',True),_f('totalMarks','Total marks','number'),_f('score','Score','number'),_f('link','Quiz link')], ["SCHEDULED","ATTEMPTED","GRADED","MISSED"], ALL, [SUPER,FACULTY], owner_scoped=False, student_create=True)

MODULES["registration"] = _m("registration", "Registration", "🪪", "Semester, subject and activity registration with approval.", [_f('semester','Semester','select',True,['Sem 1','Sem 2','Sem 3','Sem 4','Sem 5','Sem 6','Sem 7','Sem 8']),_f('subjects','Subjects / electives','textarea',True),_f('registrationDate','Registration date','date')], ["DRAFT","SUBMITTED","APPROVED","REJECTED"], [SUPER,PRINCIPAL,FACULTY,OFFICE,STUDENT], [SUPER,OFFICE,FACULTY], owner_scoped=True, student_create=True)

MODULES["resource-sharing"] = _m("resource-sharing", "Resource Sharing", "📚", "Notes, slides, lab manuals and shared study resources.", [_f('subject','Subject',required=True),_f('resourceType','Resource type','select',True,['Notes','Slides','Lab manual','Previous paper','Other']),_f('link','Resource link',required=True),_f('description','Description','textarea')], ["SHARED","VERIFIED","ARCHIVED"], ALL, [SUPER,FACULTY,LIB], owner_scoped=False, student_create=True)

MODULES["transport"] = _m("transport", "Transport", "🚌", "Bus routes, stops, pass and transport requests.", [_f('route','Route',required=True),_f('stop','Pickup stop',required=True),_f('passType','Pass type','select',False,['Monthly','Semester','Annual']),_f('validTill','Valid till','date')], ["APPLIED","ACTIVE","EXPIRED","CANCELLED"], [SUPER,PRINCIPAL,OFFICE,STUDENT], [SUPER,OFFICE], owner_scoped=True, student_create=True)
