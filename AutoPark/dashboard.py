"""Module du tableau de bord."""

import tkinter as tk
from tkinter import ttk, messagebox
from database import get_connection


# ================= CONFIGURATION =================

PARKING_CAPACITY = 50  # Change this to your real capacity

BG = "#0f172a"
SIDEBAR = "#111827"
CARD = "#1e293b"
ORANGE = "#f97316"
WHITE = "#f8fafc"
MUTED = "#94a3b8"
GREEN = "#22c55e"


# ================= DATABASE FUNCTIONS =================

def fetch_one(query, params=()):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute(query, params)
        return cursor.fetchone()
    finally:
        cursor.close()
        conn.close()


def fetch_all(query, params=()):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute(query, params)
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


# ================= DASHBOARD =================

class AutoParkDashboard:

    def __init__(self, root):
        self.root = root

        self.root.title("AutoPark - Parking Management")
        self.root.geometry("1350x800")
        self.root.minsize(1050, 650)
        self.root.configure(bg=BG)

        self.create_styles()
        self.create_layout()
        self.refresh_data()

    # ================= STYLES =================

    def create_styles(self):

        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "Treeview",
            background=CARD,
            foreground=WHITE,
            fieldbackground=CARD,
            rowheight=35,
            font=("Segoe UI", 10),
            borderwidth=0
        )

        style.configure(
            "Treeview.Heading",
            background=SIDEBAR,
            foreground=WHITE,
            font=("Segoe UI", 10, "bold"),
            padding=10
        )

        style.map(
            "Treeview",
            background=[("selected", ORANGE)],
            foreground=[("selected", "white")]
        )

    # ================= MAIN LAYOUT =================

    def create_layout(self):

        self.sidebar = tk.Frame(
            self.root,
            bg=SIDEBAR,
            width=230
        )

        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        tk.Label(
            self.sidebar,
            text="AUTOPARK",
            bg=SIDEBAR,
            fg=ORANGE,
            font=("Segoe UI", 22, "bold")
        ).pack(pady=(30, 5))

        tk.Label(
            self.sidebar,
            text="PARKING MANAGEMENT",
            bg=SIDEBAR,
            fg=MUTED,
            font=("Segoe UI", 8)
        ).pack(pady=(0, 35))

        self.create_menu_button("Dashboard", self.show_dashboard)
        self.create_menu_button("Vehicles", self.show_vehicles)
        self.create_menu_button("History", self.show_history)
        self.create_menu_button("Payments", self.show_payments)
        self.create_menu_button("Refresh Data", self.refresh_data)

        tk.Frame(
            self.sidebar,
            bg=SIDEBAR
        ).pack(expand=True)

        self.create_menu_button("Exit", self.close_app)

        self.main = tk.Frame(self.root, bg=BG)
        self.main.pack(
            side="right",
            fill="both",
            expand=True,
            padx=25,
            pady=20
        )

        self.show_dashboard()

    # ================= MENU =================

    def create_menu_button(self, text, command):

        btn = tk.Button(
            self.sidebar,
            text="  " + text,
            command=command,
            bg=SIDEBAR,
            fg=WHITE,
            activebackground=ORANGE,
            activeforeground="white",
            font=("Segoe UI", 11),
            anchor="w",
            relief="flat",
            padx=20,
            pady=13,
            cursor="hand2"
        )

        btn.pack(fill="x", padx=10, pady=3)

    # ================= PAGE MANAGEMENT =================

    def clear_main(self):

        for widget in self.main.winfo_children():
            widget.destroy()

    def create_header(self, title):

        header = tk.Frame(self.main, bg=BG)
        header.pack(fill="x", pady=(0, 20))

        tk.Label(
            header,
            text=title,
            bg=BG,
            fg=WHITE,
            font=("Segoe UI", 23, "bold")
        ).pack(side="left")

        tk.Label(
            header,
            text="AUTOPARK CONTROL CENTER",
            bg=BG,
            fg=ORANGE,
            font=("Segoe UI", 9, "bold")
        ).pack(side="right", pady=10)

    # ================= STATISTICS =================

    def create_stat_card(self, parent, title, value, color):

        card = tk.Frame(
            parent,
            bg=CARD,
            padx=18,
            pady=18
        )

        card.pack(
            side="left",
            fill="both",
            expand=True,
            padx=7
        )

        tk.Label(
            card,
            text=title,
            bg=CARD,
            fg=MUTED,
            font=("Segoe UI", 10)
        ).pack(anchor="w")

        tk.Label(
            card,
            text=str(value),
            bg=CARD,
            fg=color,
            font=("Segoe UI", 25, "bold")
        ).pack(anchor="w", pady=(10, 0))

    def get_statistics(self):

        inside = fetch_one("""
            SELECT COUNT(*) AS total
            FROM parking_sessions
            WHERE status = 'inside'
        """)["total"]

        entries = fetch_one("""
            SELECT COUNT(*) AS total
            FROM parking_sessions
            WHERE DATE(entry_time) = CURDATE()
        """)["total"]

        revenue = fetch_one("""
            SELECT COALESCE(SUM(amount), 0) AS total
            FROM payments
            WHERE payment_status = 'paid'
            AND DATE(payment_date) = CURDATE()
        """)["total"]

        return inside, entries, revenue

    # ================= TABLE =================

    def create_table(self, parent, columns, headings):

        table = ttk.Treeview(
            parent,
            columns=columns,
            show="headings"
        )

        for col, heading in zip(columns, headings):

            table.heading(col, text=heading)
            table.column(
                col,
                width=150,
                anchor="center"
            )

        table.pack(fill="both", expand=True, padx=10, pady=10)

        return table

    def load_active_vehicles(self, table):

        table.delete(*table.get_children())

        rows = fetch_all("""
            SELECT
                v.plate_number,
                ps.entry_time,
                TIMESTAMPDIFF(
                    MINUTE,
                    ps.entry_time,
                    NOW()
                ) AS duration
            FROM parking_sessions ps
            JOIN vehicles v ON v.id = ps.vehicle_id
            WHERE ps.status = 'inside'
            ORDER BY ps.entry_time DESC
        """)

        for row in rows:
            table.insert("", "end", values=(
                row["plate_number"],
                row["entry_time"],
                f'{row["duration"]} min'
            ))

    # ================= DASHBOARD PAGE =================

    def show_dashboard(self):

        self.clear_main()
        self.create_header("Dashboard Overview")

        try:
            inside, entries, revenue = self.get_statistics()

            stats = tk.Frame(self.main, bg=BG)
            stats.pack(fill="x", pady=10)

            available = max(0, PARKING_CAPACITY - inside)

            self.create_stat_card(
                stats, "Vehicles Inside", inside, ORANGE
            )

            self.create_stat_card(
                stats, "Available Spaces", available, GREEN
            )

            self.create_stat_card(
                stats, "Today's Entries", entries, WHITE
            )

            self.create_stat_card(
                stats,
                "Today's Revenue",
                f"{float(revenue):.3f} DT",
                GREEN
            )

            title = tk.Label(
                self.main,
                text="CURRENT PARKING VEHICLES",
                bg=BG,
                fg=WHITE,
                font=("Segoe UI", 14, "bold")
            )

            title.pack(anchor="w", pady=(25, 10))

            table_frame = tk.Frame(self.main, bg=BG)
            table_frame.pack(fill="both", expand=True)

            table = self.create_table(
                table_frame,
                ("plate", "entry", "duration"),
                ("Plate Number", "Entry Time", "Duration")
            )

            self.load_active_vehicles(table)

            tk.Label(
                self.main,
                text=f"Parking capacity: {PARKING_CAPACITY} spaces",
                bg=BG,
                fg=MUTED,
                font=("Segoe UI", 9)
            ).pack(anchor="w", pady=10)

        except Exception as error:
            messagebox.showerror(
                "Database Error",
                str(error)
            )

    # ================= VEHICLES PAGE =================

    def show_vehicles(self):

        self.clear_main()
        self.create_header("Active Vehicles")

        try:
            table = self.create_table(
                self.main,
                ("plate", "entry", "duration"),
                ("Plate Number", "Entry Time", "Duration")
            )

            self.load_active_vehicles(table)

        except Exception as error:
            messagebox.showerror("Error", str(error))

    # ================= HISTORY PAGE =================

    def show_history(self):

        self.clear_main()
        self.create_header("Parking History")

        try:
            rows = fetch_all("""
                SELECT
                    v.plate_number,
                    ps.entry_time,
                    ps.exit_time,
                    ps.duration_minutes,
                    ps.status
                FROM parking_sessions ps
                JOIN vehicles v ON v.id = ps.vehicle_id
                ORDER BY ps.id DESC
                LIMIT 100
            """)

            table = self.create_table(
                self.main,
                ("plate", "entry", "exit", "duration", "status"),
                ("Plate", "Entry", "Exit", "Minutes", "Status")
            )

            for row in rows:
                table.insert("", "end", values=(
                    row["plate_number"],
                    row["entry_time"],
                    row["exit_time"] or "-",
                    row["duration_minutes"] or "-",
                    row["status"]
                ))

        except Exception as error:
            messagebox.showerror("Error", str(error))

    # ================= PAYMENTS PAGE =================

    def show_payments(self):

        self.clear_main()
        self.create_header("Payment Management")

        try:
            rows = fetch_all("""
                SELECT
                    v.plate_number,
                    p.amount,
                    p.payment_status,
                    p.payment_method,
                    p.payment_date
                FROM payments p
                JOIN parking_sessions ps
                    ON ps.id = p.session_id
                JOIN vehicles v
                    ON v.id = ps.vehicle_id
                ORDER BY p.id DESC
                LIMIT 100
            """)

            table = self.create_table(
                self.main,
                ("plate", "amount", "status", "method", "date"),
                ("Plate", "Amount DT", "Status", "Method", "Date")
            )

            for row in rows:
                table.insert("", "end", values=(
                    row["plate_number"],
                    row["amount"],
                    row["payment_status"],
                    row["payment_method"] or "-",
                    row["payment_date"] or "-"
                ))

        except Exception as error:
            messagebox.showerror("Error", str(error))

    # ================= REFRESH =================

    def refresh_data(self):
        self.show_dashboard()

    # ================= EXIT =================

    def close_app(self):
        if messagebox.askyesno(
            "Exit",
            "Do you want to close AutoPark?"
        ):
            self.root.destroy()


# ================= START APPLICATION =================

if __name__ == "__main__":

    root = tk.Tk()

    app = AutoParkDashboard(root)

    root.mainloop()
