"""Historique des sessions de stationnement et des paiements."""

from datetime import datetime

import customtkinter as ctk
from tkinter import messagebox

from config import (
    COLOR_BACKGROUND,
    COLOR_CARD,
    COLOR_PRIMARY,
    COLOR_ROW,
    COLOR_SECONDARY,
    COLOR_TEXT,
    CURRENCY,
)
from database import DatabaseError, get_parking_history


def format_history_datetime(value):
    if not value:
        return "--"
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    return value.strftime("%d/%m/%Y %H:%M")


class HistoryPage(ctk.CTkFrame):
    """Page de consultation de toutes les sessions enregistrées."""

    def __init__(self, parent):
        super().__init__(parent, fg_color=COLOR_BACKGROUND)
        self.pack(fill="both", expand=True)
        self.search_var = ctk.StringVar(master=self)
        self.history_data = []
        self.create_interface()
        self.refresh_history()

    def create_interface(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=25, pady=20)

        ctk.CTkLabel(
            header,
            text="Historique du parking",
            font=("Arial", 27, "bold"),
            text_color=COLOR_TEXT,
        ).pack(side="left")

        ctk.CTkButton(
            header,
            text="↻ Actualiser",
            fg_color=COLOR_PRIMARY,
            command=self.refresh_history,
        ).pack(side="right")

        self.search_entry = ctk.CTkEntry(
            self,
            placeholder_text="Rechercher par matricule...",
            textvariable=self.search_var,
            height=40,
        )
        self.search_entry.pack(fill="x", padx=25, pady=(0, 15))
        self.search_entry.bind(
            "<KeyRelease>", lambda event: self.render_history()
        )

        self.table = ctk.CTkScrollableFrame(
            self,
            fg_color=COLOR_CARD,
            corner_radius=12,
        )
        self.table.pack(fill="both", expand=True, padx=25, pady=(0, 20))

    def refresh_history(self):
        try:
            self.history_data = get_parking_history()
        except DatabaseError as error:
            messagebox.showerror(
                "Erreur de base de données",
                str(error),
                parent=self.winfo_toplevel(),
            )
            return
        self.render_history()

    def render_history(self):
        for widget in self.table.winfo_children():
            widget.destroy()

        search = self.search_var.get().strip().upper()
        rows = [
            session for session in self.history_data
            if search in session["plate_number"].upper()
        ]
        headings = (
            "ID",
            "Matricule",
            "Place",
            "Entrée",
            "Sortie",
            "Durée",
            "Montant",
            "Paiement",
            "Mode",
        )
        header = ctk.CTkFrame(self.table, fg_color="transparent")
        header.pack(fill="x", pady=10)
        for heading in headings:
            ctk.CTkLabel(
                header,
                text=heading,
                font=("Arial", 11, "bold"),
                text_color=COLOR_PRIMARY,
            ).pack(side="left", expand=True, fill="x")

        for session in rows:
            row = ctk.CTkFrame(
                self.table,
                fg_color=COLOR_ROW,
                corner_radius=8,
            )
            row.pack(fill="x", pady=4)
            duration = session["duration_minutes"] or 0
            is_active = session["session_status"] == "inside"
            if is_active:
                entry_time = session["entry_time"]
                if isinstance(entry_time, str):
                    entry_time = datetime.fromisoformat(entry_time)
                duration = max(
                    0,
                    int((datetime.now() - entry_time).total_seconds() // 60),
                )
            amount = session["amount"] or 0
            if is_active:
                payment_status = "En cours"
            elif session["payment_status"] == "paid":
                payment_status = "Payé"
            elif session["payment_status"] == "pending":
                payment_status = "En attente"
            else:
                payment_status = "Terminée"
            values = (
                session["session_id"],
                session["plate_number"],
                session["space_code"] or "--",
                format_history_datetime(session["entry_time"]),
                format_history_datetime(session["exit_time"]),
                f"{duration // 60}h {duration % 60}min",
                "--" if is_active else f"{amount:.2f} {CURRENCY}",
                payment_status,
                session["payment_method"] or "--",
            )
            for value in values:
                ctk.CTkLabel(
                    row,
                    text=str(value),
                    text_color=COLOR_TEXT,
                    font=("Arial", 10),
                ).pack(side="left", expand=True, fill="x", padx=2, pady=12)

        if not rows:
            ctk.CTkLabel(
                self.table,
                text="Aucune session trouvée.",
                text_color=COLOR_SECONDARY,
            ).pack(pady=30)
