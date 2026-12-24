# Mobile Repair Shop Manager
# Haider Ali (242026) - BSCS 5th B
import sqlite3
import tkinter as tk
from datetime import date
from tkinter import ttk, messagebox

STATUS = ["Pending", "In Progress", "Completed", "Delivered"]


class Database:
    """All database work is kept in this class."""

    def __init__(self, path="mobile_shop.db"):
        self.con = sqlite3.connect(path)
        self.con.execute("PRAGMA foreign_keys = ON")
        self.con.executescript("""
        CREATE TABLE IF NOT EXISTS customers(
            customer_id INTEGER PRIMARY KEY, name TEXT NOT NULL,
            phone TEXT NOT NULL UNIQUE);
        CREATE TABLE IF NOT EXISTS repair_jobs(
            job_id INTEGER PRIMARY KEY,
            customer_id INTEGER NOT NULL REFERENCES customers,
            model TEXT NOT NULL, problem TEXT NOT NULL, charges REAL NOT NULL,
            status TEXT NOT NULL, job_date TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS parts(
            part_id INTEGER PRIMARY KEY, part_name TEXT NOT NULL UNIQUE,
            quantity INTEGER NOT NULL, price REAL NOT NULL);
        """)

    def run(self, sql, args=()):
        with self.con:
            return self.con.execute(sql, args)

    def add_job(self, name, phone, model, problem, charges):
        self.run("INSERT OR IGNORE INTO customers(name, phone) VALUES(?,?)", (name, phone))
        cid, saved = self.run("SELECT customer_id, name FROM customers WHERE phone=?", (phone,)).fetchone()
        if saved.lower() != name.lower():
            raise ValueError(f"This phone number belongs to {saved}.")
        self.run("INSERT INTO repair_jobs(customer_id,model,problem,charges,status,job_date) VALUES(?,?,?,?,?,?)",
                 (cid, model, problem, charges, STATUS[0], date.today().isoformat()))

    def jobs(self, text=""):
        like = f"%{text}%"
        return self.run("""SELECT job_id, name, phone, model, problem, charges, status, job_date
            FROM repair_jobs JOIN customers USING(customer_id)
            WHERE name LIKE ? OR phone LIKE ? OR model LIKE ? ORDER BY job_id""",
                        (like, like, like)).fetchall()


class App(tk.Tk):
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.title("Mobile Repair Shop Manager")
        self.geometry("960x560")
        ttk.Style(self).theme_use("clam")
        self.login_screen()

    # ---------- login ----------
    def login_screen(self):
        self.box = ttk.Frame(self, padding=30)
        self.box.place(relx=.5, rely=.45, anchor="center")
        ttk.Label(self.box, text="Mobile Repair Shop Manager", font=("Arial", 18, "bold")).grid(columnspan=2, pady=15)
        self.user, self.pw = ttk.Entry(self.box), ttk.Entry(self.box, show="*")
        for r, (label, e) in enumerate((("Username", self.user), ("Password", self.pw)), 1):
            ttk.Label(self.box, text=label).grid(row=r, column=0, sticky="w", pady=4)
            e.grid(row=r, column=1)
        ttk.Button(self.box, text="Login", command=self.login).grid(columnspan=2, pady=12)

    def login(self):
        # Fixed demo login for this single-user educational project.
        if (self.user.get(), self.pw.get()) != ("admin", "1234"):
            messagebox.showerror("Error", "Wrong username or password")
            return
        self.box.destroy()
        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True, padx=8, pady=8)
        self.jobs_tab()
        self.parts_tab()

    def make_form(self, parent, labels):
        frame = ttk.Frame(parent, padding=8)
        frame.pack(fill="x")
        entries = []
        for i, text in enumerate(labels):
            ttk.Label(frame, text=text).grid(row=0, column=i, sticky="w")
            e = ttk.Entry(frame, width=18)
            e.grid(row=1, column=i, padx=3)
            entries.append(e)
        return entries

    def make_table(self, parent, cols, widths):
        table = ttk.Treeview(parent, columns=cols, show="headings")
        for c, w in zip(cols, widths):
            table.heading(c, text=c)
            table.column(c, width=w)
        table.pack(fill="both", expand=True, padx=8, pady=8)
        return table

    # ---------- repair jobs ----------
    def jobs_tab(self):
        tab = ttk.Frame(self.tabs)
        self.tabs.add(tab, text="Repair Jobs")
        self.form = self.make_form(tab, ["Customer", "Phone", "Model", "Problem", "Charges (Rs)"])
        bar = ttk.Frame(tab, padding=(8, 0))
        bar.pack(fill="x")
        ttk.Button(bar, text="Add Job", command=self.add_job).pack(side="left")
        self.status = ttk.Combobox(bar, values=STATUS, state="readonly", width=12)
        self.status.set(STATUS[1])
        self.status.pack(side="left", padx=(15, 3))
        for text, cmd in (("Update Status", self.update_status), ("Delete", self.delete_job), ("Receipt", self.receipt)):
            ttk.Button(bar, text=text, command=cmd).pack(side="left", padx=3)
        ttk.Button(bar, text="Search", command=self.refresh_jobs).pack(side="right")
        self.search = ttk.Entry(bar)
        self.search.pack(side="right", padx=3)
        self.table = self.make_table(tab, ["ID", "Name", "Phone", "Model", "Problem", "Charges", "Status", "Date"],
                                     [35, 120, 110, 120, 170, 70, 90, 90])
        self.summary = ttk.Label(tab, padding=8)
        self.summary.pack(anchor="w")
        self.refresh_jobs()

    def refresh_jobs(self):
        self.table.delete(*self.table.get_children())
        for row in self.db.jobs(self.search.get().strip()):
            self.table.insert("", "end", iid=row[0], values=row)
        total, pending, earned = self.db.run("""SELECT COUNT(*),
            COALESCE(SUM(status IN ('Pending','In Progress')),0),
            COALESCE(SUM(CASE WHEN status='Delivered' THEN charges END),0) FROM repair_jobs""").fetchone()
        self.summary.config(text=f"Total jobs: {total}    Open jobs: {pending}    Earnings: Rs {earned:.0f}")

    def add_job(self):
        name, phone, model, problem, charges = [e.get().strip() for e in self.form]
        try:
            if not (name and model and problem):
                raise ValueError("Please fill all fields.")
            if not (phone.isdigit() and len(phone) == 11):
                raise ValueError("Phone number must be 11 digits.")
            amount = float(charges)
            if not 0 <= amount < 1_000_000:
                raise ValueError("Charges must be between 0 and 999999.")
            self.db.add_job(name, phone, model, problem, amount)
        except ValueError as error:
            messagebox.showerror("Invalid input", str(error))
            return
        for e in self.form:
            e.delete(0, "end")
        self.refresh_jobs()

    def selected(self):
        if not self.table.selection():
            messagebox.showwarning("Select", "Please select a job first.")
            return None
        return int(self.table.selection()[0])

    def update_status(self):
        job = self.selected()
        if job:
            self.db.run("UPDATE repair_jobs SET status=? WHERE job_id=?", (self.status.get(), job))
            self.refresh_jobs()

    def delete_job(self):
        job = self.selected()
        if job and messagebox.askyesno("Confirm", "Delete this job?"):
            self.db.run("DELETE FROM repair_jobs WHERE job_id=?", (job,))
            self.refresh_jobs()

    def receipt(self):
        job = self.selected()
        if job:
            v = self.table.item(job)["values"]
            row = next(r for r in self.db.jobs() if r[0] == job)
            text = (f"Job No : {row[0]}\nDate   : {row[7]}\nName   : {row[1]}\nPhone  : {row[2]}\n"
                    f"Model  : {row[3]}\nProblem: {row[4]}\nStatus : {v[6]}\n\nTotal  : Rs {row[5]:.0f}")
            win = tk.Toplevel(self)
            win.title("Receipt")
            win.geometry("320x260+320+150")
            tk.Label(win, text=text, font=("Courier", 11), justify="left", padx=20, pady=20).pack()

    # ---------- spare parts ----------
    def parts_tab(self):
        tab = ttk.Frame(self.tabs)
        self.tabs.add(tab, text="Spare Parts")
        self.pform = self.make_form(tab, ["Part name", "Quantity", "Price (Rs)"])
        ttk.Button(tab, text="Save Part", command=self.save_part).pack(anchor="w", padx=8)
        self.ptable = self.make_table(tab, ["ID", "Part", "Quantity", "Price"], [50, 300, 100, 100])
        self.refresh_parts()

    def save_part(self):
        name, qty, price = [e.get().strip() for e in self.pform]
        try:
            qty, price = int(qty), float(price)
            if not name or qty < 0 or price < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid input", "Enter a name, quantity and price.")
            return
        # Same part name again means update the old record.
        self.db.run("""INSERT INTO parts(part_name,quantity,price) VALUES(?,?,?)
            ON CONFLICT(part_name) DO UPDATE SET quantity=excluded.quantity, price=excluded.price""",
                    (name, qty, price))
        self.refresh_parts()

    def refresh_parts(self):
        self.ptable.delete(*self.ptable.get_children())
        for row in self.db.run("SELECT * FROM parts"):
            self.ptable.insert("", "end", values=row)


if __name__ == "__main__":
    App(Database()).mainloop()
