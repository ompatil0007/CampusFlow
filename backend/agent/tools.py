import datetime, re
from database import get_connection

def today_lectures(user_id):
    conn=get_connection(); u=conn.execute("SELECT departmentId FROM users WHERE id=?",(user_id,)).fetchone()
    day=datetime.date.today().weekday()
    rows=conn.execute("SELECT l.startTime,l.endTime,l.room,s.name subject FROM lecture_slots l JOIN subjects s ON s.id=l.subjectId WHERE l.dayOfWeek=? AND l.departmentId IN (0,?) ORDER BY l.startTime",(day,u["departmentId"] if u else 0)).fetchall()
    conn.close(); return [dict(r) for r in rows]

def attendance(user_id):
    conn=get_connection()
    rows=conn.execute("SELECT s.name subject,a.present,a.total FROM attendance_records a JOIN subjects s ON s.id=a.subjectId WHERE a.studentId=?",(user_id,)).fetchall(); conn.close()
    out=[]
    for r in rows:
        pct=round(100*r["present"]/r["total"],1) if r["total"] else 0; need=0
        while r["total"]+need and (r["present"]+need)/(r["total"]+need)<0.75: need+=1
        out.append({**dict(r),"percentage":pct,"lecturesNeededFor75":need})
    return out

def assignments_due(days=7):
    conn=get_connection()
    rows=conn.execute("SELECT title,dueDate FROM assignments WHERE dueDate BETWEEN date('now') AND date('now',?) ORDER BY dueDate",(f"+{days} days",)).fetchall(); conn.close()
    return [dict(r) for r in rows]

def store_status(category="LIB"):
    conn=get_connection(); r=conn.execute("SELECT status FROM stores WHERE category=?",(category,)).fetchone(); conn.close()
    return {"category":category,"open":bool(r["status"]) if r else False}

def search_notices(query):
    conn=get_connection()
    rows=conn.execute("SELECT title,description,category,link FROM spreadsheets WHERE category IN ('NOTICE','NOTES') AND (title LIKE ? OR description LIKE ?) LIMIT 5",(f"%{query}%",f"%{query}%")).fetchall(); conn.close()
    return [dict(r) for r in rows]

INTENTS=[(r"next lecture|today.*lecture|timetable|schedule|class", "today_lectures"),
(r"attendance|75|bunk|present", "attendance"),
(r"assignment|due|homework", "assignments_due"),
(r"library|lib open", "library_status"),
(r"store|godown|co-?op", "store_status"),
(r"notice|note|circular", "search_notices")]

def answer(query: str, user_id: int) -> dict:
    q=query.lower()
    for pattern,intent in INTENTS:
        if re.search(pattern,q):
            if intent=="today_lectures": data=today_lectures(user_id); text="; ".join(f"{d['startTime']} {d['subject']} ({d['room']})" for d in data) or "No lectures today."
            elif intent=="attendance": data=attendance(user_id); text="; ".join(f"{d['subject']}: {d['percentage']}%"+(f", attend next {d['lecturesNeededFor75']} for 75%" if d['lecturesNeededFor75'] else "") for d in data) or "No attendance records yet."
            elif intent=="assignments_due": data=assignments_due(); text="; ".join(f"{d['title']} due {d['dueDate']}" for d in data) or "Nothing due this week."
            elif intent=="library_status": data=store_status("LIB"); text=f"Library is {'open' if data['open'] else 'closed'}."
            elif intent=="store_status": data=store_status("GODOWN"); text=f"Co-op store is {'open' if data['open'] else 'closed'}."
            else: data=search_notices(query); text="; ".join(d["title"] for d in data) or "No matching notice/note found."
            return {"intent":intent,"answer":text,"sources":data,"grounded":bool(data)}
    return {"intent":"unknown","answer":"I don't know yet — try: next lecture, my attendance, assignments due, library open?","sources":[],"grounded":False}
