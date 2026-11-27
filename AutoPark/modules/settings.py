"""Paramètres des tarifs et des moyens de paiement."""

from tkinter import messagebox

import customtkinter as ctk

from config import (
    COLOR_BACKGROUND,
    COLOR_CARD,
    COLOR_PRIMARY,
    COLOR_SECONDARY,
    COLOR_TEXT,
    CURRENCY,
)
from database import (
    DatabaseError,
    get_payment_settings,
    save_payment_settings,
)


class SettingsPage(ctk.CTkFrame):
    """Page de configuration des tarifs et moyens acceptés."""

    def __init__(self, parent):
        super().__init__(parent, fg_color=COLOR_BACKGROUND)
        self.pack(fill="both", expand=True)
        self.price_inputs = {}
        self.create_interface()
        self.load_settings()

    def create_interface(self):
        ctk.CTkLabel(
            self,
            text="Paramètres de paiement",
            font=("Arial", 27, "bold"),
            text_color=COLOR_TEXT,
        ).pack(anchor="w", padx=25, pady=(25, 20))

        card = ctk.CTkFrame(self, fg_color=COLOR_CARD, corner_radius=12)
        card.pack(fill="x", padx=25, pady=5)

        ctk.CTkLabel(
            card,
            text="Tarifs de stationnement",
            font=("Arial", 18, "bold"),
            text_color=COLOR_PRIMARY,
        ).pack(anchor="w", padx=20, pady=(18, 5))

        ctk.CTkLabel(
            card,
            text="Ces tarifs sont appliqués au calcul effectué lors d'une sortie.",
            text_color=COLOR_SECONDARY,
            font=("Arial", 12),
        ).pack(anchor="w", padx=20, pady=(0, 12))

        for key, label in (
            ("first_30_minutes", "Jusqu'à 30 minutes"),
            ("first_hour", "De 31 à 60 minutes"),
            ("extra_hour", "Chaque heure supplémentaire commencée"),
        ):
            line = ctk.CTkFrame(card, fg_color="transparent")
            line.pack(fill="x", padx=20, pady=6)
            ctk.CTkLabel(
                line,
                text=label,
                text_color=COLOR_TEXT,
                anchor="w",
            ).pack(side="left", fill="x", expand=True)
            entry = ctk.CTkEntry(line, width=150, placeholder_text="0.000")
            entry.pack(side="right")
            ctk.CTkLabel(
                line,
                text=CURRENCY,
                text_color=COLOR_SECONDARY,
            ).pack(side="right", padx=8)
            self.price_inputs[key] = entry

        ctk.CTkLabel(
            card,
            text="Moyens acceptés (séparés par des virgules)",
            text_color=COLOR_TEXT,
        ).pack(anchor="w", padx=20, pady=(15, 5))
        self.methods_input = ctk.CTkEntry(
            card,
            height=40,
            placeholder_text="Espèces, Carte bancaire",
        )
        self.methods_input.pack(fill="x", padx=20, pady=(0, 20))

        ctk.CTkButton(
            self,
            text="Enregistrer les paramètres",
            height=42,
            fg_color=COLOR_PRIMARY,
            command=self.save_settings,
        ).pack(anchor="e", padx=25, pady=18)

    def load_settings(self):
        try:
            settings = get_payment_settings()
        except (DatabaseError, RuntimeError, ValueError) as error:
            messagebox.showerror(
                "Erreur de base de données",
                str(error),
                parent=self.winfo_toplevel(),
            )
            return

        for key, entry in self.price_inputs.items():
            entry.delete(0, "end")
            entry.insert(0, str(settings[key]))
        self.methods_input.delete(0, "end")
        self.methods_input.insert(0, ", ".join(settings["payment_methods"]))

    def save_settings(self):
        methods = [
            method.strip()
            for method in self.methods_input.get().split(",")
        ]
        try:
            save_payment_settings(
                self.price_inputs["first_30_minutes"].get(),
                self.price_inputs["first_hour"].get(),
                self.price_inputs["extra_hour"].get(),
                methods,
            )
        except ValueError as error:
            messagebox.showwarning(
                "Paramètres invalides",
                str(error),
                parent=self.winfo_toplevel(),
            )
            return
        except (DatabaseError, RuntimeError) as error:
            messagebox.showerror(
                "Erreur",
                str(error),
                parent=self.winfo_toplevel(),
            )
            return

        messagebox.showinfo(
            "Paramètres enregistrés",
            "Les tarifs et moyens de paiement ont été mis à jour.",
            parent=self.winfo_toplevel(),
        )
