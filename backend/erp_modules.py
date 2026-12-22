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
