"""Consultation et export de l'historique des paiements."""

import csv
from contextlib import closing
from datetime import datetime
from tkinter import filedialog, messagebox

import customtkinter as ctk

from config import (
    APP_NAME,
    COLOR_BACKGROUND,
    COLOR_CARD,
    COLOR_PRIMARY,
    COLOR_ROW,
    COLOR_SECONDARY,
    COLOR_SUCCESS,
    COLOR_TEXT,
    CURRENCY,
)
from database import get_connection


def get_payment_totals():
    """Retourne les recettes du jour, du mois et le total encaissé."""
    with closing(get_connection()) as conn:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("""
                SELECT
                    COALESCE(SUM(
                        CASE
                            WHEN payment_status = 'paid'
                             AND DATE(payment_date) = CURDATE()
                            THEN amount ELSE 0
                        END
                    ), 0) AS today,
                    COALESCE(SUM(
                        CASE
                            WHEN payment_status = 'paid'
                             AND DATE_FORMAT(payment_date, '%Y-%m')
                                = DATE_FORMAT(CURDATE(), '%Y-%m')
                            THEN amount ELSE 0
                        END
                    ), 0) AS month,
                    COALESCE(SUM(
                        CASE
                            WHEN payment_status = 'paid'
                            THEN amount ELSE 0
                        END
                    ), 0) AS total
                FROM payments
            """)
            return cursor.fetchone()
        finally:
            cursor.close()


def get_payments():
    """Retourne les paiements avec les informations de stationnement."""
    with closing(get_connection()) as conn:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("""
                SELECT
                    pay.id AS payment_id,
                    pay.amount,
                    pay.payment_method,
                    pay.payment_date AS payment_time,
                    s.id AS session_id,
                    s.entry_time,
                    s.exit_time,
                    s.duration_minutes,
                    v.plate_number,
                    p.space_code
                FROM payments pay
                JOIN parking_sessions s ON s.id = pay.session_id
                JOIN vehicles v ON v.id = s.vehicle_id
                JOIN parking_spaces p ON p.id = s.space_id
                ORDER BY pay.id DESC
            """)
            return cursor.fetchall()
        finally:
            cursor.close()


def format_ticket_datetime(value):
    if not value:
        return "--"
    timestamp = (
        value if isinstance(value, datetime) else datetime.fromisoformat(value)
    )
    return timestamp.strftime("%d/%m/%Y %H:%M:%S")


def format_ticket(payment):
    """Formate un ticket de stationnement en texte."""
    entry_display = format_ticket_datetime(payment["entry_time"])
    exit_display = format_ticket_datetime(payment["exit_time"])
    duration = payment["duration_minutes"] or 0

    return f"""========================================
              {APP_NAME}
       TICKET DE STATIONNEMENT
========================================

Numero de ticket : {payment['payment_id']}
Matricule        : {payment['plate_number']}
Emplacement      : {payment['space_code']}

Date d'entree    : {entry_display}
Date de sortie   : {exit_display}

Duree            : {duration // 60}h {duration % 60}min

----------------------------------------
Montant paye     : {payment['amount']:.2f} {CURRENCY}
Mode de paiement : {payment['payment_method']}
----------------------------------------

       Merci de votre visite !
========================================
"""


class PaymentsPage(ctk.CTkFrame):
    """Page de consultation des paiements enregistrés."""

    def __init__(self, parent):
        super().__init__(parent, fg_color=COLOR_BACKGROUND)
        self.pack(fill="both", expand=True)

        self.search_var = ctk.StringVar(master=self)
        self.payments_data = []

        self.create_interface()
        self.refresh_payments()

    def create_interface(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=25, pady=20)

        ctk.CTkLabel(
            header,
            text="Gestion des paiements",
            font=("Arial", 27, "bold"),
            text_color=COLOR_TEXT,
        ).pack(side="left")

        ctk.CTkButton(
            header,
            text="↻ Actualiser",
            fg_color=COLOR_PRIMARY,
            command=self.refresh_payments,
        ).pack(side="right")

        stats = ctk.CTkFrame(self, fg_color="transparent")
        stats.pack(fill="x", padx=20, pady=5)

        self.today_label = self.create_stat(
            stats, "Recettes aujourd'hui", f"0.00 {CURRENCY}"
        )
        self.month_label = self.create_stat(
            stats, "Recettes du mois", f"0.00 {CURRENCY}"
        )
        self.total_label = self.create_stat(
            stats, "Total encaissé", f"0.00 {CURRENCY}"
        )

        search_frame = ctk.CTkFrame(self, fg_color="transparent")
        search_frame.pack(fill="x", padx=25, pady=15)

        self.search_input = ctk.CTkEntry(
            search_frame,
            placeholder_text="Rechercher par matricule...",
            textvariable=self.search_var,
            height=40,
        )
        self.search_input.pack(
            side="left", fill="x", expand=True, padx=(0, 10)
        )
        self.search_input.bind("<KeyRelease>", self.on_search_key_release)

        ctk.CTkButton(
            search_frame,
            text="Exporter CSV",
            fg_color="#2563EB",
            command=self.export_csv,
        ).pack(side="right")

        ctk.CTkLabel(
            self,
            text="Historique des transactions",
            font=("Arial", 19, "bold"),
            text_color=COLOR_TEXT,
        ).pack(anchor="w", padx=30, pady=(5, 10))

        self.table = ctk.CTkScrollableFrame(
            self,
            fg_color=COLOR_CARD,
            corner_radius=12,
        )
        self.table.pack(fill="both", expand=True, padx=25, pady=(0, 20))

    def create_stat(self, parent, title, value):
        card = ctk.CTkFrame(
            parent,
            fg_color=COLOR_CARD,
            corner_radius=12,
            height=95,
        )
        card.pack(side="left", fill="both", expand=True, padx=7)

        ctk.CTkLabel(
            card,
            text=title,
            font=("Arial", 12),
            text_color=COLOR_SECONDARY,
        ).pack(pady=(12, 4))

        label = ctk.CTkLabel(
            card,
            text=value,
            font=("Arial", 23, "bold"),
            text_color=COLOR_SUCCESS,
        )
        label.pack(pady=(0, 10))
        return label

    def refresh_payments(self):
        totals = get_payment_totals()
        self.today_label.configure(
            text=f"{totals['today']:.2f} {CURRENCY}"
        )
        self.month_label.configure(
            text=f"{totals['month']:.2f} {CURRENCY}"
        )
        self.total_label.configure(
            text=f"{totals['total']:.2f} {CURRENCY}"
        )

        self.payments_data = get_payments()
        self.refresh_table()

    def refresh_table(self):
        for widget in self.table.winfo_children():
            widget.destroy()

        search = self.search_var.get().strip().upper()
        filtered = [
            payment for payment in self.payments_data
            if search in payment["plate_number"].upper()
        ]

        header = ctk.CTkFrame(self.table, fg_color="transparent")
        header.pack(fill="x", pady=10)
        for heading in (
            "ID",
            "Matricule",
            "Place",
            "Durée",
            "Montant",
            "Mode",
            "Ticket",
        ):
            ctk.CTkLabel(
                header,
                text=heading,
                font=("Arial", 11, "bold"),
                text_color=COLOR_PRIMARY,
            ).pack(side="left", expand=True, fill="x")

        for payment in filtered:
            row = ctk.CTkFrame(
                self.table,
                fg_color=COLOR_ROW,
                corner_radius=8,
            )
            row.pack(fill="x", pady=4)

            duration = payment["duration_minutes"] or 0
            values = (
                payment["payment_id"],
                payment["plate_number"],
                payment["space_code"],
                f"{duration // 60}h {duration % 60}min",
                f'{payment["amount"]:.2f} {CURRENCY}',
                payment["payment_method"],
            )
            for value in values:
                ctk.CTkLabel(
                    row,
                    text=str(value),
                    text_color=COLOR_TEXT,
                    font=("Arial", 10),
                ).pack(side="left", expand=True, fill="x", padx=2, pady=12)

            ctk.CTkButton(
                row,
                text="Ticket",
                width=65,
                height=30,
                fg_color=COLOR_PRIMARY,
                command=lambda selected=payment: self.create_ticket(selected),
            ).pack(side="left", padx=5)

        if not filtered:
            ctk.CTkLabel(
                self.table,
                text="Aucun paiement trouvé.",
                text_color=COLOR_SECONDARY,
            ).pack(pady=30)

    def on_search_key_release(self, event):
        if event.widget is self.search_input:
            self.refresh_table()

    def create_ticket(self, payment):
        path = filedialog.asksaveasfilename(
            parent=self.winfo_toplevel(),
            defaultextension=".txt",
            initialfile=f"Ticket_{payment['payment_id']}.txt",
            filetypes=[("Fichier texte", "*.txt")],
        )
        if not path:
            return

        try:
            with open(path, "w", encoding="utf-8") as file:
                file.write(format_ticket(payment))
        except OSError as error:
            messagebox.showerror(
                "Erreur",
                str(error),
                parent=self.winfo_toplevel(),
            )
            return

        messagebox.showinfo(
            "Ticket créé",
            f"Ticket enregistré :\n{path}",
            parent=self.winfo_toplevel(),
        )

    def export_csv(self):
        if not self.payments_data:
            messagebox.showwarning(
                "Export",
                "Aucun paiement à exporter.",
                parent=self.winfo_toplevel(),
            )
            return

        path = filedialog.asksaveasfilename(
            parent=self.winfo_toplevel(),
            defaultextension=".csv",
            initialfile=f"{APP_NAME}_Paiements.csv",
            filetypes=[("Fichier CSV", "*.csv")],
        )
        if not path:
            return

        try:
            with open(
                path,
                "w",
                newline="",
                encoding="utf-8-sig",
            ) as file:
                writer = csv.writer(file, delimiter=";")
                writer.writerow([
                    "ID",
                    "Matricule",
                    "Emplacement",
                    "Entrée",
                    "Sortie",
                    "Durée (minutes)",
                    f"Montant ({CURRENCY})",
                    "Mode de paiement",
                    "Date paiement",
                ])
                for payment in self.payments_data:
                    writer.writerow([
                        payment["payment_id"],
                        payment["plate_number"],
                        payment["space_code"],
                        payment["entry_time"],
                        payment["exit_time"],
                        payment["duration_minutes"],
                        payment["amount"],
                        payment["payment_method"],
                        payment["payment_time"],
                    ])
        except (OSError, csv.Error) as error:
            messagebox.showerror(
                "Erreur",
                str(error),
                parent=self.winfo_toplevel(),
            )
            return

        messagebox.showinfo(
            "Export réussi",
            "Les paiements ont été exportés.",
            parent=self.winfo_toplevel(),
        )
