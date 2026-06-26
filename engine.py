import urllib.parse
from datetime import datetime, timedelta

class ManagementEngine:
    VALID_CENTERS = ["Alpha Smouha", "Alpha Miami", "Alpha Bek", "Diamond", "Glory", "Alpha San", "West"]

    @staticmethod
    def calculate_student_metrics(student, sessions_list):
        center_sessions = [sess for sess in sessions_list if sess.get("center") == student["center"] or not sess.get("center")]
        total_sessions = len(center_sessions)
        
        present_records = [att for att in student.get("attendance", []) if att["status"] == "Present"]
        attended = len(present_records)
        
        att_percentage = (attended / total_sessions * 100) if total_sessions > 0 else 100.0
        remaining_balance = student["total_fees"] - student["fees_paid"]
        
        return {
            "attendance_percentage": round(att_percentage, 2),
            "remaining_balance": max(0.0, round(remaining_balance, 2)),
            "sessions_attended": attended
        }

    @staticmethod
    def filter_students(students, center=None, search_query=None, sessions=None, att_status=None):
        filtered = {}
        for s_id, s_data in students.items():
            if center and center != "All" and s_data["center"] != center:
                continue
            if search_query:
                q = search_query.lower()
                if not (q in s_data["name"].lower() or q in s_id or q in s_data["phone"] or q in s_data["parent_phone"]):
                    continue
            if att_status and att_status != "All" and sessions:
                # Filter by status on the latest session
                if s_data.get("attendance"):
                    latest_status = s_data["attendance"][-1]["status"]
                    if latest_status != att_status:
                        continue
                elif att_status == "Absent":
                    pass 
                else:
                    continue
            filtered[s_id] = s_data
        return filtered

    @staticmethod
    def generate_whatsapp_url(student, metrics, template):
        message = template.format(
            name=student["name"],
            parent=student["parent_phone"],
            sessions_count=metrics["sessions_attended"],
            att_pct=metrics["attendance_percentage"],
            paid=student["fees_paid"],
            rem=metrics["remaining_balance"]
        )
        phone = student["parent_phone"].strip().replace("+", "").replace(" ", "")
        return f"https://web.whatsapp.com/send?phone={phone}&text={urllib.parse.quote(message)}"

    @staticmethod
    def add_highlight(db, s_id, s_name, h_type, notes, remaining_sess=0):
        duration = db.data["settings"]["highlight_durations"].get(h_type, 3)
        expiry = (datetime.now() + timedelta(days=duration)).strftime("%Y-%m-%d")
        
        # Avoid duplicate highlights for the same type/student
        db.data["highlights"] = [h for h in db.data["highlights"] if not (h["student_id"] == s_id and h["type"] == h_type)]
        
        db.data["highlights"].append({
            "student_id": s_id,
            "student_name": s_name,
            "type": h_type,
            "notes": notes,
            "expiry_date": expiry,
            "remaining_sessions": remaining_sess
        })
        db.save_all()