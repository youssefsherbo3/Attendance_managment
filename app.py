import tkinter as tk
from tkinter import ttk, messagebox
import webbrowser
from datetime import datetime
from database import DatabaseManager
from engine import ManagementEngine

class StudentManagementApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Alpha Workspace Production - Student Management System")
        self.root.geometry("1280x750")
        
        self.db = DatabaseManager()
        self.engine = ManagementEngine()
        
        self.selected_center = tk.StringVar(value=self.db.data["settings"]["default_center"])
        
        self.setup_ui()
        self.setup_shortcuts()
        self.refresh_student_table()
        self.refresh_sessions_list()
        self.refresh_highlights_pane()

    def setup_ui(self):
        # Navbar Top Controls
        top_bar = ttk.Frame(self.root, padding=8)
        top_bar.pack(fill=tk.X)
        
        ttk.Label(top_bar, text="Branch Center:").pack(side=tk.LEFT, padx=3)
        self.center_filter = ttk.Combobox(top_bar, values=["All"] + self.engine.VALID_CENTERS, width=15, state="readonly")
        self.center_filter.set("All")
        self.center_filter.pack(side=tk.LEFT, padx=5)
        self.center_filter.bind("<<ComboboxSelected>>", lambda e: self.refresh_student_table())

        ttk.Label(top_bar, text="Status:").pack(side=tk.LEFT, padx=3)
        self.status_filter = ttk.Combobox(top_bar, values=["All", "Present", "Absent"], width=10, state="readonly")
        self.status_filter.set("All")
        self.status_filter.pack(side=tk.LEFT, padx=5)
        self.status_filter.bind("<<ComboboxSelected>>", lambda e: self.refresh_student_table())

        ttk.Label(top_bar, text="🔍 Search (F):").pack(side=tk.LEFT, padx=3)
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(top_bar, textvariable=self.search_var, width=22)
        self.search_entry.pack(side=tk.LEFT, padx=5)
        self.search_var.trace_add("write", lambda *args: self.refresh_student_table())

        # Quick Control Panel Actions
        ttk.Button(top_bar, text="+ Add Student (N)", command=self.open_add_student_modal).pack(side=tk.RIGHT, padx=4)
        ttk.Button(top_bar, text="♻ Trash Box", command=self.open_trash_manager).pack(side=tk.RIGHT, padx=4)
        ttk.Button(top_bar, text="⚙ System Settings", command=self.open_settings_panel).pack(side=tk.RIGHT, padx=4)

        # Primary Multi-tab interface
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Tab Modules
        self.roster_frame = ttk.Frame(self.notebook)
        self.sessions_frame = ttk.Frame(self.notebook)
        self.reports_frame = ttk.Frame(self.notebook)
        self.highlights_frame = ttk.Frame(self.notebook)
        
        self.notebook.add(self.roster_frame, text="👥 Student Directory Matrix")
        self.notebook.add(self.sessions_frame, text="📅 Session & Fast Attendance Operations")
        self.notebook.add(self.highlights_frame, text="🚨 Live Dynamic System Highlights")
        self.notebook.add(self.reports_frame, text="📊 Analytic Reports Engine")

        self.build_roster_tab()
        self.build_sessions_tab()
        self.build_highlights_tab()
        self.build_reports_tab()

    # --- ROSTER ARCHITECTURE ---
    def build_roster_tab(self):
        main_split = ttk.PanedWindow(self.roster_frame, orient=tk.HORIZONTAL)
        main_split.pack(fill=tk.BOTH, expand=True)

        table_frame = ttk.Frame(main_split)
        main_split.add(table_frame, weight=3)

        cols = ("id", "name", "center", "phone", "parent_phone", "total", "paid", "balance", "att")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings", selectmode="browse")
        
        headers = {"id": "Student ID", "name": "Student Name", "center": "Center Base", "phone": "Phone", 
                   "parent_phone": "Parent Phone", "total": "Total Fees", "paid": "Paid", "balance": "Remaining", "att": "Att %"}
        for c, text in headers.items():
            self.tree.heading(c, text=text, command=lambda _c=c: self.sort_tree_column(_c, False))
            self.tree.column(c, width=100, anchor=tk.CENTER if c not in ["name"] else tk.W)

        self.tree.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)
        self.tree.bind("<Double-1>", lambda e: self.open_student_dashboard())

        scroll = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scroll.set)
        scroll.pack(fill=tk.Y, side=tk.RIGHT)

    def sort_tree_column(self, col, reverse):
        l = [(self.tree.set(k, col), k) for k in self.tree.get_children("")]
        try:
            l.sort(key=lambda t: float(t[0].replace('$', '').replace('%', '')), reverse=reverse)
        except ValueError:
            l.sort(reverse=reverse)
        for index, (val, k) in enumerate(l):
            self.tree.move(k, "", index)
        self.tree.heading(col, command=lambda: self.sort_tree_column(col, not reverse))

    def refresh_student_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        filtered = self.engine.filter_students(
            self.db.data["students"],
            center=self.center_filter.get(),
            search_query=self.search_var.get(),
            sessions=self.db.data["sessions"],
            att_status=self.status_filter.get()
        )
        for s_id, s in filtered.items():
            m = self.engine.calculate_student_metrics(s, self.db.data["sessions"])
            self.tree.insert("", tk.END, values=(
                s["id"], s["name"], s["center"], s["phone"], s["parent_phone"],
                f"${s['total_fees']}", f"${s['fees_paid']}", f"${m['remaining_balance']}", f"{m['attendance_percentage']}%"
            ))

    # --- SESSIONS & FAST ATTENDANCE ENGINE ---
    def build_sessions_tab(self):
        left_pane = ttk.LabelFrame(self.sessions_frame, text="Manage Master Sessions", padding=10)
        left_pane.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)

        form = ttk.Frame(left_pane)
        form.pack(fill=tk.X, pady=5)
        ttk.Label(form, text="Name:").grid(row=0, column=0, padx=2)
        self.sess_name_ent = ttk.Entry(form, width=15)
        self.sess_name_ent.grid(row=0, column=1, padx=2)
        ttk.Label(form, text="Fee:").grid(row=0, column=2, padx=2)
        self.sess_fee_ent = ttk.Entry(form, width=8)
        self.sess_fee_ent.grid(row=0, column=3, padx=2)
        
        ttk.Label(form, text="Center:").grid(row=0, column=4, padx=2)
        self.sess_center_cb = ttk.Combobox(form, values=self.engine.VALID_CENTERS, width=12, state="readonly")
        self.sess_center_cb.set(self.db.data["settings"]["default_center"])
        self.sess_center_cb.grid(row=0, column=5, padx=2)

        ttk.Button(form, text="Create Session Instance", command=self.add_session_instance).grid(row=0, column=6, padx=5)

        self.sess_tree = ttk.Treeview(left_pane, columns=("id", "name", "center", "date", "fee"), show="headings")
        self.sess_tree.heading("id", text="ID"); self.sess_tree.heading("name", text="Session Name")
        self.sess_tree.heading("center", text="Center Assignment"); self.sess_tree.heading("date", text="Date Instance"); self.sess_tree.heading("fee", text="Cost Rate")
        self.sess_tree.pack(fill=tk.BOTH, expand=True, pady=5)
        self.sess_tree.bind("<<TreeviewSelect>>", lambda e: self.sync_fast_attendance_target())

        # Fast Attendance Panel Layout
        right_pane = ttk.LabelFrame(self.sessions_frame, text="⚡ Scanner Field & Fast Attendance Matrix", padding=10)
        right_pane.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)

        scanner_frame = ttk.Frame(right_pane)
        scanner_frame.pack(fill=tk.X, pady=5)
        ttk.Label(scanner_frame, text="Scan/Input Student ID:").pack(side=tk.LEFT)
        self.scanner_field = ttk.Entry(scanner_frame, font=("Arial", 14), width=15)
        self.scanner_field.pack(side=tk.LEFT, padx=10)
        self.scanner_field.bind("<Return>", lambda e: self.process_fast_attendance())

        # Fast Control Interactions Info Map
        info_banner = ttk.Label(right_pane, text="Shortcuts Active:\n[Spacebar] -> Toggle Selected Absent/Present\n[E Key] -> Fast Quiz Matrix Score Entry Mode", justify=tk.LEFT, font=("Arial", 9, "italic"))
        info_banner.pack(fill=tk.X, pady=5)

        self.fast_att_tree = ttk.Treeview(right_pane, columns=("id", "name", "status", "quiz", "payment"), show="headings")
        self.fast_att_tree.heading("id", text="ID"); self.fast_att_tree.heading("name", text="Name")
        self.fast_att_tree.heading("status", text="Status Mapping"); self.fast_att_tree.heading("quiz", text="Quiz Grade"); self.fast_att_tree.heading("payment", text="Paid Transact")
        self.fast_att_tree.pack(fill=tk.BOTH, expand=True)

    def add_session_instance(self):
        name = self.sess_name_ent.get()
        fee = self.sess_fee_ent.get()
        center = self.sess_center_cb.get()
        if name and fee:
            self.db.data["sessions"].append({
                "id": str(len(self.db.data["sessions"]) + 5001),
                "name": name, "fee": float(fee), "center": center,
                "date": datetime.now().strftime("%Y-%m-%d")
            })
            self.db.save_all()
            self.refresh_sessions_list()
            self.sess_name_ent.delete(0, tk.END); self.sess_fee_ent.delete(0, tk.END)

    def refresh_sessions_list(self):
        for item in self.sess_tree.get_children(): self.sess_tree.delete(item)
        # Sorted inverse by creation date
        for sess in sorted(self.db.data["sessions"], key=lambda x: x['date'], reverse=True):
            self.sess_tree.insert("", tk.END, values=(sess["id"], sess["name"], sess["center"], sess["date"], f"${sess['fee']}"))

    def sync_fast_attendance_target(self):
        for item in self.fast_att_tree.get_children(): self.fast_att_tree.delete(item)
        sel = self.sess_tree.selection()
        if not sel: return
        sess_id = self.sess_tree.item(sel[0], "values")[0]
        sess_center = self.sess_tree.item(sel[0], "values")[2]

        for s_id, s in self.db.data["students"].items():
            if s["center"] == sess_center or sess_center == "All":
                status = "Not Logged"
                quiz = "-"
                payment = "-"
                for att in s.get("attendance", []):
                    if att["session_id"] == sess_id:
                        status = att["status"]
                        quiz = att.get("quiz", "-")
                        payment = f"${att.get('payment', 0.0)}"
                self.fast_att_tree.insert("", tk.END, values=(s["id"], s["name"], status, quiz, payment))

    def process_fast_attendance(self):
        s_id = self.scanner_field.get().strip()
        self.scanner_field.delete(0, tk.END)
        sel = self.sess_tree.selection()
        if not sel or not s_id: return
        sess_id = self.sess_tree.item(sel[0], "values")[0]
        
        if s_id in self.db.data["students"]:
            student = self.db.data["students"][s_id]
            self.log_attendance_direct(student, sess_id, "Present", payment=0.0, quiz="-")
            self.sync_fast_attendance_target()
            self.refresh_student_table()
        else:
            messagebox.showerror("Error", f"Student ID {s_id} lookup failed.")

    def log_attendance_direct(self, student, sess_id, status, payment=0.0, quiz="-"):
        # Remove old matching attendance record if exists
        student["attendance"] = [a for a in student.get("attendance", []) if a["session_id"] != sess_id]
        student["attendance"].append({
            "session_id": sess_id,
            "date": datetime.now().strftime("%Y-%m-%d"),
            "status": status,
            "time": datetime.now().strftime("%H:%M:%S"),
            "payment": float(payment),
            "quiz": quiz
        })
        if float(payment) > 0:
            student["fees_paid"] += float(payment)
            student["payments"].append({"amount": float(payment), "date": datetime.now().strftime("%Y-%m-%d"), "session": sess_id})
            self.engine.add_highlight(self.db, student["id"], student["name"], "payment", f"Payment transaction processed: ${payment}")
            
        if status == "Absent":
            # Generate absence highlight flag
            self.engine.add_highlight(self.db, student["id"], student["name"], "absence", "Automated tracking alert: Flagged absent.")
            
        self.db.save_all()

    # --- HIGHLIGHTS SYSTEM ---
    def build_highlights_tab(self):
        self.high_tree = ttk.Treeview(self.highlights_frame, columns=("id", "name", "type", "notes", "expiry"), show="headings")
        self.high_tree.heading("id", text="Student ID"); self.high_tree.heading("name", text="Name")
        self.high_tree.heading("type", text="Highlight Notification"); self.high_tree.heading("notes", text="Logs/Details"); self.high_tree.heading("expiry", text="Expiration Date")
        self.high_tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    def refresh_highlights_pane(self):
        for item in self.high_tree.get_children(): self.high_tree.delete(item)
        for h in self.db.data.get("highlights", []):
            self.high_tree.insert("", tk.END, values=(h["student_id"], h["student_name"], h["type"].upper(), h["notes"], h["expiry_date"]))

    # --- ANALYTIC REPORTS GENERATION ENGINE ---
    def build_reports_tab(self):
        btn_frame = ttk.Frame(self.reports_frame, padding=10)
        btn_frame.pack(fill=tk.X)
        
        ttk.Button(btn_frame, text="Generate 📋 Summary Report", command=lambda: self.run_report_pipeline("summary")).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Generate 📄 Detailed Report", command=lambda: self.run_report_pipeline("detailed")).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Generate 📈 Attendance Statistics", command=lambda: self.run_report_pipeline("statistics")).pack(side=tk.LEFT, padx=5)

        self.report_display = tk.Text(self.reports_frame, wrap=tk.WORD, font=("Courier", 10))
        self.report_display.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    def run_report_pipeline(self, mode):
        self.report_display.delete('1.0', tk.END)
        out = []
        out.append(f"=== ALPHA MANAGEMENT EXECUTIVE REPORT: {mode.upper()} ===")
        out.append(f"Generated Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n" + "-"*50 + "\n")
        
        students = self.db.data["students"]
        sessions = self.db.data["sessions"]
        
        if mode == "summary":
            out.append(f"Total Enrolled Student Base Capacity: {len(students)}")
            out.append(f"Active Monitored Course Sessions: {len(sessions)}")
            for center in self.engine.VALID_CENTERS:
                c_count = sum(1 for s in students.values() if s["center"] == center)
                out.append(f" Branch [{center}]: {c_count} active students mapped.")
        elif mode == "detailed":
            for s_id, s in students.items():
                m = self.engine.calculate_student_metrics(s, sessions)
                out.append(f"ID: {s_id} | Name: {s['name']} | Center: {s['center']}\n -> Phone: {s['phone']} | Parent contact: {s['parent_phone']}\n -> Accounts ledger: Paid ${s['fees_paid']} of total ${s['total_fees']}. Bal: ${m['remaining_balance']}\n")
        elif mode == "statistics":
            for s_id, s in students.items():
                m = self.engine.calculate_student_metrics(s, sessions)
                out.append(f"Student: {s['name']} ({s_id}) -> Attendance Ratio: {m['attendance_percentage']}% [Sessions Attended: {m['sessions_attended']}]")
                
        self.report_display.insert(tk.END, "\n".join(out))

    # --- INTERACTIVE COMPLEX MODALS & DASHBOARD ---
    def open_add_student_modal(self):
        modal = tk.Toplevel(self.root)
        modal.title("Provision New Student Profile Ledger")
        modal.geometry("400x420")
        
        fields = ["Full Name", "Phone Number", "Parent Phone", "Total Baseline Fees Allocation"]
        entries = {}
        for f in fields:
            ttk.Label(modal, text=f"{f}:").pack(pady=2)
            ent = ttk.Entry(modal, width=32)
            ent.pack(pady=2)
            entries[f] = ent
            
        ttk.Label(modal, text="Primary Branch Assignment:").pack(pady=2)
        center_cb = ttk.Combobox(modal, values=self.engine.VALID_CENTERS, state="readonly")
        center_cb.set(self.selected_center.get())
        center_cb.pack(pady=2)
        
        def commit():
            if not entries["Full Name"].get(): return
            s_id = self.db.add_student(
                name=entries["Full Name"].get(), center=center_cb.get(),
                phone=entries["Phone Number"].get(), parent_phone=entries["Parent Phone"].get(),
                total_fees=entries["Total Baseline Fees Allocation"].get() if entries["Total Baseline Fees Allocation"].get() else 0.0
            )
            messagebox.showinfo("Success", f"Profile stored. ID: {s_id}")
            modal.destroy()
            self.refresh_student_table()
        ttk.Button(modal, text="Save Data & Commit (S)", command=commit).pack(pady=20)

    def open_student_dashboard(self):
        sel = self.tree.selection()
        if not sel: return
        s_id = self.tree.item(sel[0], "values")[0]
        student = self.db.data["students"][s_id]
        
        dash = tk.Toplevel(self.root)
        dash.title(f"📈 Dashboard Matrix Panel: {student['name']} ({s_id})")
        dash.geometry("700x550")
        
        d_nb = ttk.Notebook(dash)
        d_nb.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # TAB A1: Basic info editor layout
        t1 = ttk.Frame(d_nb); d_nb.add(t1, text="Basic Profile Metadata")
        fields = ["Name", "Phone", "Parent Phone", "Total Fees"]
        ents = {}
        for f in fields:
            ttk.Label(t1, text=f"{f}:").pack(pady=2)
            e = ttk.Entry(t1, width=30)
            val = student["name"] if f=="Name" else student["phone"] if f=="Phone" else student["parent_phone"] if f=="Parent Phone" else str(student["total_fees"])
            e.insert(0, val)
            e.pack(pady=2)
            ents[f] = e
            
        ttk.Label(t1, text="Center Branch Base:").pack(pady=2)
        c_cb = ttk.Combobox(t1, values=self.engine.VALID_CENTERS, state="readonly")
        c_cb.set(student["center"])
        c_cb.pack(pady=2)

        def save_modifications():
            self.db.update_student(s_id, ents["Name"].get(), c_cb.get(), ents["Phone"].get(), ents["Parent Phone"].get(), ents["Total Fees"].get())
            messagebox.showinfo("Saved", "Record altered accurately across dat array.")
            self.refresh_student_table()
        ttk.Button(t1, text="Save Changes (S)", command=save_modifications).pack(pady=10)

        # TAB A2: Attendance Records Log
        t2 = ttk.Frame(d_nb); d_nb.add(t2, text="Attendance History")
        att_t = ttk.Treeview(t2, columns=("sess", "date", "status", "quiz", "paid"), show="headings")
        att_t.heading("sess", text="Session ID"); att_t.heading("date", text="Logged Date"); att_t.heading("status", text="Status"); att_t.heading("quiz", text="Quiz Grade"); att_t.heading("paid", text="Paid Out")
        att_t.pack(fill=tk.BOTH, expand=True)
        for a in student.get("attendance", []):
            att_t.insert("", tk.END, values=(a["session_id"], a["date"], a["status"], a.get("quiz", "-"), f"${a.get('payment', 0.0)}"))

        # TAB A3: Payment Management Tracking Ledger
        t3 = ttk.Frame(d_nb); d_nb.add(t3, text="Payment History Ledger")
        pay_t = ttk.Treeview(t3, columns=("amt", "date", "session"), show="headings")
        pay_t.heading("amt", text="Amount Paid"); pay_t.heading("date", text="Transaction Date"); pay_t.heading("session", text="Associated Class Session Ref")
        pay_t.pack(fill=tk.BOTH, expand=True, pady=5)
        for p in student.get("payments", []):
            pay_t.insert("", tk.END, values=(f"${p['amount']}", p["date"], p.get("session", "Direct")))
            
        p_frame = ttk.Frame(t3)
        p_frame.pack(fill=tk.X, pady=5)
        ttk.Label(p_frame, text="Log Payment Transact Amount:").pack(side=tk.LEFT)
        pay_amt = ttk.Entry(p_frame, width=10)
        pay_amt.pack(side=tk.LEFT, padx=5)
        
        def execute_payment():
            amt = float(pay_amt.get())
            student["fees_paid"] += amt
            student["payments"].append({"amount": amt, "date": datetime.now().strftime("%Y-%m-%d"), "session": "Direct Manual Panel"})
            self.engine.add_highlight(self.db, student["id"], student["name"], "payment", f"Manual backend transactional payment posting: ${amt}")
            self.db.save_all()
            dash.destroy()
            self.refresh_student_table()
            self.refresh_highlights_pane()
        ttk.Button(p_frame, text="Submit Payment Execution", command=execute_payment).pack(side=tk.LEFT, padx=5)

        # Operational Footer Controls
        foot = ttk.Frame(dash, padding=5)
        foot.pack(fill=tk.X)
        
        def send_wa():
            metrics = self.engine.calculate_student_metrics(student, self.db.data["sessions"])
            url = self.engine.generate_whatsapp_url(student, metrics, self.db.data["settings"]["whatsapp_template"])
            webbrowser.open(url)
        ttk.Button(foot, text="📱 Dispatch WhatsApp Parent Notification Report", command=send_wa).pack(side=tk.LEFT, padx=5)
        
        def tr_del():
            if messagebox.askyesno("Confirm Action", "Send this student record to the Trash safe database?"):
                self.db.move_to_trash(s_id)
                dash.destroy()
                self.refresh_student_table()
        ttk.Button(foot, text="🗑 Trash Profile", command=tr_del).pack(side=tk.RIGHT, padx=5)

    def open_trash_manager(self):
        win = tk.Toplevel(self.root)
        win.title("Isolated Trashed Data Core Management")
        win.geometry("500x350")
        
        box = tk.Listbox(win, font=("Arial", 11))
        box.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        for s_id, s in self.db.data["trash"].items():
            box.insert(tk.END, f"{s_id} - {s['name']} [Origin Branch: {s['center']}]")
            
        def process_restore():
            sel = box.curselection()
            if not sel: return
            s_id = box.get(sel[0]).split(" - ")[0]
            self.db.restore_from_trash(s_id)
            win.destroy(); self.refresh_student_table()
            
        def process_purge():
            sel = box.curselection()
            if not sel: return
            s_id = box.get(sel[0]).split(" - ")[0]
            if messagebox.askyesno("⚠️ Danger", "Permanently delete this record? Data recovery will be impossible."):
                self.db.permanent_delete(s_id)
                win.destroy(); self.refresh_student_table()

        bf = ttk.Frame(win)
        bf.pack(fill=tk.X, pady=10)
        ttk.Button(bf, text="Restore Checked Profile Instance", command=process_restore).pack(side=tk.LEFT, padx=15)
        ttk.Button(bf, text="🔥 Permanent Destroy Evacuate", command=process_purge).pack(side=tk.RIGHT, padx=15)

    def open_settings_panel(self):
        win = tk.Toplevel(self.root)
        win.title("System Matrix Settings Panel")
        win.geometry("500x400")
        
        ttk.Label(win, text="WhatsApp Message Dispatch Template Engine Configuration:").pack(pady=5)
        txt = tk.Text(win, height=6, width=55, font=("Arial", 10))
        txt.insert("1.0", self.db.data["settings"]["whatsapp_template"])
        txt.pack(pady=5)
        
        ttk.Label(win, text="System Branch Default Target Center:").pack(pady=5)
        c_cb = ttk.Combobox(win, values=self.engine.VALID_CENTERS, state="readonly")
        c_cb.set(self.db.data["settings"]["default_center"])
        c_cb.pack(pady=5)
        
        def save_settings():
            self.db.data["settings"]["whatsapp_template"] = txt.get("1.0", tk.END).strip()
            self.db.data["settings"]["default_center"] = c_cb.get()
            self.db.save_all()
            win.destroy()
        ttk.Button(win, text="Commit & Update Configurations (S)", command=save_settings).pack(pady=20)

    # --- SHORTCUT BINDING DEFINITIONS ---
    def setup_shortcuts(self):
        self.root.bind("<Key-f>", lambda e: self.search_entry.focus_set())
        self.root.bind("<Key-n>", lambda e: self.open_add_student_modal())
        self.root.bind("<Key-s>", lambda e: [self.db.save_all(), messagebox.showinfo("Saved", "System arrays compiled and saved to disk safely.")])
        self.root.bind("<space>", lambda e: self.fast_toggle_attendance_status())
        self.root.bind("<Key-e>", lambda e: self.fast_quiz_score_entry())

    def fast_toggle_attendance_status(self):
        # Triggered from spacebar shortcut inside the Fast Attendance view matrix
        sel = self.fast_att_tree.selection()
        sess_sel = self.sess_tree.selection()
        if not sel or not sess_sel: return
        s_id = self.fast_att_tree.item(sel[0], "values")[0]
        sess_id = self.sess_tree.item(sess_sel[0], "values")[0]
        
        student = self.db.data["students"][s_id]
        current_status = self.fast_att_tree.item(sel[0], "values")[2]
        new_status = "Absent" if current_status != "Absent" else "Present"
        
        self.log_attendance_direct(student, sess_id, new_status)
        self.sync_fast_attendance_target()
        self.refresh_student_table()
        self.refresh_highlights_pane()

    def fast_quiz_score_entry(self):
        sel = self.fast_att_tree.selection()
        sess_sel = self.sess_tree.selection()
        if not sel or not sess_sel: return
        s_id = self.fast_att_tree.item(sel[0], "values")[0]
        sess_id = self.sess_tree.item(sess_sel[0], "values")[0]
        
        modal = tk.Toplevel(self.root)
        modal.title("Quick Quiz Score Entry Window (E)")
        modal.geometry("300x150")
        
        ttk.Label(modal, text="Input Quiz Numerical Value/Grade:").pack(pady=10)
        ent = ttk.Entry(modal, font=("Arial", 12), width=10)
        ent.pack()
        ent.focus_set()
        
        def save():
            student = self.db.data["students"][s_id]
            for att in student.get("attendance", []):
                if att["session_id"] == sess_id:
                    att["quiz"] = ent.get()
            self.db.save_all()
            modal.destroy()
            self.sync_fast_attendance_target()
        ent.bind("<Return>", lambda e: save())
        ttk.Button(modal, text="Save Grade Entry", command=save).pack(pady=10)

if __name__ == "__main__":
    root = tk.Tk()
    app = StudentManagementApp(root)
    root.mainloop()