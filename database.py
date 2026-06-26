import json
import os
from datetime import datetime

class DatabaseManager:
    def __init__(self):
        self.files = {
            "students": "students.dat",
            "sessions": "sessions.dat",
            "settings": "settings.dat",
            "highlights": "highlights.dat",
            "trash": "trashed_students.dat"
        }
        self.data = {}
        self.init_db()

    def init_db(self):
        default_data = {
            "students": {},
            "sessions": [],
            "settings": {
                "whatsapp_template": "Hello {parent},\nRegarding student: {name}.\nSessions Attended: {sessions_count}\nAttendance Rate: {att_pct}%\nFees Paid: ${paid}\nRemaining Balance: ${rem}",
                "default_center": "Alpha Smouha",
                "highlight_colors": {"absence": "#ffcccc", "payment": "#ccffcc"},
                "highlight_durations": {"absence": 7, "payment": 3},
                "visible_columns": ["ID", "Name", "Center", "Phone", "Parent Phone", "Total Fees", "Paid", "Balance", "Att %"]
            },
            "highlights": [],
            "trash": {}
        }

        for key, filepath in self.files.items():
            if not os.path.exists(filepath) or os.path.getsize(filepath) == 0:
                with open(filepath, 'w', encoding='utf-8') as f:
                    json.dump(default_data[key], f, indent=4)
            
            with open(filepath, 'r', encoding='utf-8') as f:
                try:
                    self.data[key] = json.load(f)
                except json.JSONDecodeError:
                    self.data[key] = default_data[key]

    def save_all(self):
        for key, filepath in self.files.items():
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(self.data[key], f, indent=4)

    def generate_student_id(self):
        existing_ids = list(map(int, self.data["students"].keys())) + list(map(int, self.data["trash"].keys()))
        if not existing_ids:
            return "1001"
        return str(max(existing_ids) + 1)

    def add_student(self, name, center, phone, parent_phone, total_fees):
        student_id = self.generate_student_id()
        self.data["students"][student_id] = {
            "id": student_id,
            "name": name,
            "center": center,
            "phone": phone,
            "parent_phone": parent_phone,
            "total_fees": float(total_fees),
            "fees_paid": 0.0,
            "attendance": [], 
            "payments": [],
            "registration_date": datetime.now().strftime("%Y-%m-%d")
        }
        self.save_all()
        return student_id

    def update_student(self, s_id, name, center, phone, parent_phone, total_fees):
        if s_id in self.data["students"]:
            self.data["students"][s_id].update({
                "name": name, "center": center, "phone": phone,
                "parent_phone": parent_phone, "total_fees": float(total_fees)
            })
            self.save_all()

    def move_to_trash(self, student_id):
        if student_id in self.data["students"]:
            self.data["trash"][student_id] = self.data["students"].pop(student_id)
            self.save_all()
            return True
        return False

    def restore_from_trash(self, student_id):
        if student_id in self.data["trash"]:
            self.data["students"][student_id] = self.data["trash"].pop(student_id)
            self.save_all()
            return True
        return False

    def permanent_delete(self, student_id):
        if student_id in self.data["trash"]:
            del self.data["trash"][student_id]
            self.save_all()
            return True
        return False