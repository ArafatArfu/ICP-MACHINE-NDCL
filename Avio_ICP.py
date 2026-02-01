import customtkinter as ctk
from tkinter import filedialog, messagebox
import os
import threading
from datetime import datetime
import mysql.connector
import csv

# --- Configuration Files ---
CONFIG_FILE = "avio200_machine_config.txt"
DB_CONFIG_FILE = "avio200_database_config.txt"

class AVIO200CSVExtractorApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Window Setup
        self.title("AVIO 200 | © 2026 Metro Solution LTD")
        self.geometry("1150x750")
        
        # State Variables
        self.total_inserted_rows = 0

        # UI Layout
        self.setup_ui()
        
        # Load Config
        self.load_config()
        self.update_clock()
        
        # Default Theme
        self.change_appearance_mode("Dark")

    def setup_ui(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- Sidebar ---
        self.sidebar = ctk.CTkFrame(self, width=250, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        
        self.logo_label = ctk.CTkLabel(self.sidebar, text="AVIO 200", 
                                      font=ctk.CTkFont(size=24, weight="bold"),
                                      text_color=("black", "white"))
        self.logo_label.pack(pady=(30, 5))
        
        self.sub_logo = ctk.CTkLabel(self.sidebar, text="CSV AUTOMATION PRO", 
                                    font=ctk.CTkFont(size=10), text_color="gray")
        self.sub_logo.pack(pady=(0, 30))

        # Sidebar Navigation
        self.btn_extract = self.create_side_btn("Extract CSV Data", "play", self.select_csv_files)
        self.btn_db = self.create_side_btn("Database Settings", "db", self.open_db_config)
        self.btn_save = self.create_side_btn("Save Configuration", "save", self.save_config)

        # Theme Selector at Bottom
        self.theme_box = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        self.theme_box.pack(side="bottom", fill="x", padx=20, pady=20)
        
        ctk.CTkLabel(self.theme_box, text="Appearance:", font=ctk.CTkFont(size=11), text_color=("black", "white")).pack(pady=5)
        self.appearance_mode_menu = ctk.CTkOptionMenu(self.theme_box, 
                                                    values=["Dark", "Light", "Lavender"], 
                                                    command=self.change_appearance_mode)
        self.appearance_mode_menu.pack(fill="x")

    def create_side_btn(self, text, icon, command=None):
        btn = ctk.CTkButton(self.sidebar, text=text, height=40, fg_color="transparent", anchor="w", 
                            text_color=("black", "white"),
                            hover_color=("gray80", "gray25"), command=command)
        btn.pack(fill="x", padx=20, pady=5)
        return btn

    def setup_main_content(self):
        # এই অংশটি ড্যাশবোর্ড কার্ড এবং ইনপুট ফিল্ড তৈরি করবে
        self.main_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.main_frame.grid(row=0, column=1, sticky="nsew", padx=30, pady=20)

        # Header
        self.header = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.header.pack(fill="x", pady=(0, 20))
        
        self.header_title = ctk.CTkLabel(self.header, text="Operational Dashboard", 
                                        font=ctk.CTkFont(size=22, weight="bold"),
                                        text_color=("black", "white"))
        self.header_title.pack(side="left")
        
        self.clock_label = ctk.CTkLabel(self.header, text="", font=ctk.CTkFont(family="Consolas", size=14),
                                       text_color=("black", "white"))
        self.clock_label.pack(side="right")

        # Stats Cards
        self.stats_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.stats_frame.pack(fill="x", pady=10)

        self.card_rows = self.create_card(self.stats_frame, "TOTAL INSERTED ROWS", "0", "#3a7ebf")
        self.card_machine = self.create_card(self.stats_frame, "ACTIVE MACHINE ID", "NONE", "#2ecc71")
        self.card_code = self.create_card(self.stats_frame, "TEST CODE", "N/A", "#f39c12")

        # Input Form Card
        self.form_card = ctk.CTkFrame(self.main_frame, border_width=1, border_color=("gray70", "gray30"))
        self.form_card.pack(fill="x", pady=10, padx=5)
        
        inner_form = ctk.CTkFrame(self.form_card, fg_color="transparent")
        inner_form.pack(padx=20, pady=20, fill="x")

        # Form Grid
        labels = ["Machine ID", "User ID", "Sample ID", "Test Code"]
        self.entries = {}
        
        for i, label in enumerate(labels):
            row, col = divmod(i, 2)
            ctk.CTkLabel(inner_form, text=label, font=ctk.CTkFont(weight="bold"), text_color=("black", "white")).grid(row=row*2, column=col, sticky="w", padx=10)
            entry = ctk.CTkEntry(inner_form, width=350, placeholder_text=f"Enter {label}")
            entry.grid(row=row*2+1, column=col, padx=10, pady=(5, 15), sticky="w")
            self.entries[label] = entry

        # Action Button
        self.extract_btn = ctk.CTkButton(self.main_frame, text="SELECT CSV FOR AUTOMATION", 
                                        height=50, font=ctk.CTkFont(size=14, weight="bold"),
                                        fg_color="#1f538d", hover_color="#1a457a",
                                        command=self.select_csv_files)
        self.extract_btn.pack(fill="x", padx=5, pady=10)

        # Status Log
        ctk.CTkLabel(self.main_frame, text="SYSTEM ACTIVITY LOG", font=ctk.CTkFont(size=12, weight="bold"), text_color=("black", "white")).pack(anchor="w", padx=5, pady=(10, 5))
        self.status_box = ctk.CTkTextbox(self.main_frame, height=250, border_width=1, border_color=("gray70", "gray30"))
        self.status_box.pack(fill="both", expand=True, padx=5, pady=(0, 10))

    def create_card(self, parent, title, value, color):
        card = ctk.CTkFrame(parent, height=100, border_width=1, border_color=("gray70", "gray30"))
        card.pack(side="left", fill="both", expand=True, padx=5)
        ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=11, weight="bold"), text_color="gray").pack(pady=(15, 0))
        val_label = ctk.CTkLabel(card, text=value, font=ctk.CTkFont(size=20, weight="bold"), text_color=color)
        val_label.pack(pady=(0, 15))
        return val_label

    def setup_ui(self):
        # Initial setup redirect to setup_main_content
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # Sidebar remains same
        self.sidebar = ctk.CTkFrame(self, width=240, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        
        # Re-using common parts
        self.logo_label = ctk.CTkLabel(self.sidebar, text="AVIO 200", font=ctk.CTkFont(size=24, weight="bold"), text_color=("black", "white"))
        self.logo_label.pack(pady=(30, 5))
        self.sub_logo = ctk.CTkLabel(self.sidebar, text="AVIO AUTOMATION SYSTEM", font=ctk.CTkFont(size=10), text_color="gray")
        self.sub_logo.pack(pady=(0, 30))

        self.create_side_btn("Extract CSV", "play", self.select_csv_files)
        self.create_side_btn("DB Config", "settings", self.open_db_config)
        self.create_side_btn("Save Settings", "save", self.save_config)

        self.theme_box = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        self.theme_box.pack(side="bottom", fill="x", padx=20, pady=20)
        self.appearance_mode_menu = ctk.CTkOptionMenu(self.theme_box, values=["Dark", "Light", "Lavender"], command=self.change_appearance_mode)
        self.appearance_mode_menu.pack(fill="x")

        # Main frame
        self.setup_main_content()

    def change_appearance_mode(self, new_mode):
        if new_mode == "Lavender":
            ctk.set_appearance_mode("Light")
            self.configure(fg_color="#F3E5F5") 
            self.sidebar.configure(fg_color="#E1BEE7")
            self.form_card.configure(fg_color="#F3E5F5")
            self.status_box.configure(fg_color="#FFFFFF", text_color="black")
        elif new_mode == "Light":
            ctk.set_appearance_mode("Light")
            self.configure(fg_color="#ebebeb")
            self.sidebar.configure(fg_color="#dbdbdb")
            self.form_card.configure(fg_color="#f9f9f9")
            self.status_box.configure(fg_color="#FFFFFF", text_color="black")
        else:
            ctk.set_appearance_mode("Dark")
            self.configure(fg_color="#242424")
            self.sidebar.configure(fg_color="#1a1a1a")
            self.form_card.configure(fg_color="#2b2b2b")
            self.status_box.configure(fg_color="#1d1d1d", text_color="white")

    def update_clock(self):
        now = datetime.now().strftime("%H:%M:%S | %d-%b-%Y")
        self.clock_label.configure(text=now)
        self.after(1000, self.update_clock)

    # --- Logic: Config load/save ---
    def save_config(self):
        try:
            m_id = self.entries["Machine ID"].get().strip()
            t_code = self.entries["Test Code"].get().strip()
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                f.write(m_id + "\n")
                f.write(t_code + "\n")
            self.card_machine.configure(text=m_id.upper() if m_id else "NONE")
            self.card_code.configure(text=t_code.upper() if t_code else "N/A")
            self.log_status("Configuration saved successfully.")
            messagebox.showinfo("Success", "Configuration saved.")
        except Exception as e:
            self.log_status(f"Error saving config: {e}")

    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    lines = f.read().splitlines()
                    if len(lines) >= 1:
                        self.entries["Machine ID"].insert(0, lines[0])
                        self.card_machine.configure(text=lines[0].upper())
                    if len(lines) >= 2:
                        self.entries["Test Code"].insert(0, lines[1])
                        self.card_code.configure(text=lines[1].upper())
                self.log_status("Config loaded.")
            except Exception as e:
                self.log_status(f"Error loading config: {e}")

    # --- Logic: DB Config ---
    def open_db_config(self):
        win = ctk.CTkToplevel(self)
        win.title("Database Connection")
        win.geometry("400x500")
        win.attributes("-topmost", True)
        
        is_lavender = self.appearance_mode_menu.get() == "Lavender"
        win.configure(fg_color="#F3E5F5" if is_lavender else ("#ebebeb", "#242424"))
        
        ctk.CTkLabel(win, text="Database Settings", font=ctk.CTkFont(size=18, weight="bold"), text_color=("black", "white")).pack(pady=20)
        
        entries = {}
        labels = ["Host", "Port", "User", "Password", "Database"]
        for label in labels:
            container = ctk.CTkFrame(win, fg_color="transparent")
            container.pack(fill="x", padx=40, pady=5)
            ctk.CTkLabel(container, text=label, text_color=("black", "white")).pack(anchor="w")
            ent = ctk.CTkEntry(container, show="*" if label == "Password" else None)
            ent.pack(fill="x")
            entries[label] = ent

        if os.path.exists(DB_CONFIG_FILE):
            try:
                with open(DB_CONFIG_FILE, "r", encoding="utf-8") as f:
                    for label, line in zip(labels, f.read().splitlines()):
                        entries[label].insert(0, line)
            except: pass

        def save():
            try:
                with open(DB_CONFIG_FILE, "w", encoding="utf-8") as f:
                    for label in labels: f.write(entries[label].get().strip() + "\n")
                win.destroy()
                self.log_status("Database settings updated.")
            except Exception as e:
                messagebox.showerror("Error", str(e))

        ctk.CTkButton(win, text="Save Connection", command=save, height=40).pack(pady=30)

    # --- Logic: CSV Extraction ---
    def select_csv_files(self):
        files = filedialog.askopenfilenames(filetypes=[("CSV Files", "*.csv")])
        if not files: return

        xeqpid = self.entries["Machine ID"].get().strip()
        xuser = self.entries["User ID"].get().strip()
        xsampleid = self.entries["Sample ID"].get().strip()
        xcode = self.entries["Test Code"].get().strip()

        if not all([xeqpid, xuser, xsampleid, xcode]):
            messagebox.showwarning("Incomplete Data", "Please fill Machine ID, User ID, Sample ID, and Test Code.")
            return

        for filepath in files:
            self.log_status(f"Processing: {os.path.basename(filepath)}")
            rows = self.extract_csv_data(filepath)
            if rows:
                inserted = self.insert_to_db(rows, xeqpid, xuser, xcode, xsampleid)
                self.total_inserted_rows += inserted
                self.card_rows.configure(text=str(self.total_inserted_rows))
                self.log_status(f"✅ Success: {inserted} rows from {os.path.basename(filepath)}")

    def extract_csv_data(self, filepath):
        rows = []
        try:
            with open(filepath, "r", encoding="utf-8-sig") as f:
                reader = csv.reader(f)
                for line in reader:
                    if len(line) < 46: continue
                    rows.append({
                        "xmachinesample": line[11], "seq_no": line[13], "test_date": line[26],
                        "analyte_name": line[37], "corr_intensity": line[38], "conc_calib": line[39],
                        "std_dev_calib": line[40], "calib_units": line[41], "conc_sample": line[42],
                        "std_dev_sample": line[43], "sample_units": line[44], "rsd": line[45]
                    })
            return rows
        except Exception as e:
            self.log_status(f"Error reading CSV: {e}")
            return []

    def insert_to_db(self, rows, xeqpid, xuser, xcode, xsampleid):
        try:
            if not os.path.exists(DB_CONFIG_FILE): raise Exception("DB config missing")
            with open(DB_CONFIG_FILE, "r") as f: host, port, db_user, pwd, db = f.read().splitlines()
            
            conn = mysql.connector.connect(host=host, port=port, user=db_user, password=pwd, database=db)
            cursor = conn.cursor()
            sql = """INSERT INTO avio200_rawdata (xmachinesample, seq_no, test_date, xeqpid, xcode, xuser, xsampleid,
                     analyte_name, corr_intensity, conc_calib, std_dev_calib, calib_units, conc_sample, 
                     std_dev_sample, sample_units, rsd) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"""
            
            inserted = 0
            for r in rows:
                cursor.execute(sql, (r["xmachinesample"], r["seq_no"], r["test_date"], xeqpid, xcode, xuser, xsampleid,
                                     r["analyte_name"], r["corr_intensity"], r["conc_calib"], r["std_dev_calib"], 
                                     r["calib_units"], r["conc_sample"], r["std_dev_sample"], r["sample_units"], r["rsd"]))
                inserted += 1
            conn.commit()
            cursor.close()
            conn.close()
            return inserted
        except Exception as e:
            self.log_status(f"Database error: {e}")
            return 0

    def log_status(self, msg):
        now = datetime.now().strftime("%H:%M:%S")
        self.status_box.insert("end", f"[{now}] {msg}\n")
        self.status_box.see("end")

if __name__ == "__main__":
    app = AVIO200CSVExtractorApp()
    app.mainloop()