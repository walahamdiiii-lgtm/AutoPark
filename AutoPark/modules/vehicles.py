
import customtkinter as ctk
from tkinter import messagebox
from datetime import datetime

from database import (
    DatabaseError,
    ParkingFullError,
    VehicleNotParkedError,
    VehicleAlreadyParkedError,
    calculate_parking_amount,
    get_exit_quote,
    get_connection,
    get_payment_settings,
    register_vehicle_entry,
    register_vehicle_exit,
)
from modules.payment_dialog import choose_payment_method

from config import (
    COLOR_BACKGROUND,
    COLOR_CARD,
    COLOR_PRIMARY,
    COLOR_SUCCESS,
    COLOR_DANGER,
    COLOR_ROW,
    COLOR_TEXT,
    COLOR_SECONDARY
)


class VehiclesPage(ctk.CTkFrame):

    def __init__(self, parent):
        super().__init__(parent, fg_color=COLOR_BACKGROUND)

        self.pack(fill="both", expand=True)

        self.search_var = ctk.StringVar()

        self.create_interface()
        self.refresh_vehicles()

        # Actualisation automatique toutes les 30 secondes
        self.after(30000, self.auto_refresh)

    # ==================================
    # INTERFACE PRINCIPALE
    # ==================================

    def create_interface(self):

        header = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )
        header.pack(fill="x", padx=25, pady=20)

        ctk.CTkLabel(
            header,
            text="Gestion des véhicules",
            font=("Arial", 27, "bold"),
            text_color=COLOR_TEXT
        ).pack(side="left")

        ctk.CTkButton(
            header,
            text="↻ Actualiser",
            fg_color=COLOR_PRIMARY,
            command=self.refresh_vehicles
        ).pack(side="right")

        # FORMULAIRE D'ENTREE

        self.create_entry_form()

        # RECHERCHE

        search_frame = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )
        search_frame.pack(fill="x", padx=25, pady=15)

        ctk.CTkLabel(
            search_frame,
            text="Véhicules actuellement dans le parking",
            font=("Arial", 18, "bold"),
            text_color=COLOR_TEXT
        ).pack(anchor="w", pady=(0, 10))

        self.search_input = ctk.CTkEntry(
            search_frame,
            placeholder_text="Rechercher un matricule...",
            textvariable=self.search_var,
            height=40
        )

        self.search_input.pack(
            side="left",
            fill="x",
            expand=True,
            padx=(0, 10)
        )

        self.search_input.bind(
            "<KeyRelease>",
            lambda event: self.refresh_vehicles()
        )

        ctk.CTkButton(
            search_frame,
            text="Rechercher",
            width=120,
            command=self.refresh_vehicles
        ).pack(side="right")

        # TABLEAU

        self.table = ctk.CTkScrollableFrame(
            self,
            fg_color=COLOR_CARD,
            corner_radius=12
        )

        self.table.pack(
            fill="both",
            expand=True,
            padx=25,
            pady=(0, 20)
        )

    # ==================================
    # FORMULAIRE D'ENTREE
    # ==================================

    def create_entry_form(self):

        form = ctk.CTkFrame(
            self,
            fg_color=COLOR_CARD,
            corner_radius=12
        )

        form.pack(fill="x", padx=25, pady=5)

        ctk.CTkLabel(
            form,
            text="Enregistrer une entrée",
            font=("Arial", 18, "bold"),
            text_color=COLOR_PRIMARY
        ).pack(anchor="w", padx=20, pady=(15, 10))

        fields = ctk.CTkFrame(
            form,
            fg_color="transparent"
        )
        fields.pack(fill="x", padx=15, pady=10)

        self.plate_input = ctk.CTkEntry(
            fields,
            placeholder_text="Matricule du véhicule",
            height=42
        )
        self.plate_input.pack(
            side="left",
            fill="x",
            expand=True,
            padx=5
        )

        self.type_input = ctk.CTkOptionMenu(
            fields,
            values=["Voiture", "Moto", "Camion"],
            height=42
        )
        self.type_input.pack(side="left", padx=5)

        ctk.CTkButton(
            fields,
            text="+ Enregistrer l'entrée",
            height=42,
            fg_color=COLOR_SUCCESS,
            hover_color="#16A34A",
            command=self.register_entry
        ).pack(side="left", padx=5)

        ctk.CTkLabel(
            form,
            text="L'heure et la place seront attribuées automatiquement.",
            text_color=COLOR_SECONDARY,
            font=("Arial", 11)
        ).pack(anchor="w", padx=20, pady=(0, 12))

    # ==================================
    # ENREGISTRER UNE ENTREE
    # ==================================

    def register_entry(self):
        plate = self.plate_input.get().strip().upper()
        vehicle_type = self.type_input.get()

        try:
            entry = register_vehicle_entry(plate, vehicle_type)
        except VehicleAlreadyParkedError as error:
            messagebox.showwarning(
                "Véhicule déjà présent",
                str(error),
            )
            return
        except ParkingFullError as error:
            messagebox.showwarning("Parking complet", str(error))
            return
        except ValueError as error:
            messagebox.showwarning("Entrée impossible", str(error))
            return
        except (DatabaseError, RuntimeError) as error:
            messagebox.showerror("Erreur", str(error))
            return

        self.plate_input.delete(0, "end")
        messagebox.showinfo(
            "Entrée enregistrée",
            f"Matricule : {entry['plate_number']}\n"
            f"Emplacement : {entry['space_code']}\n"
            f"Heure : {entry['entry_time']}",
        )
        self.refresh_vehicles()

    # ==================================
    # RECUPERER LES VEHICULES PRESENTS
    # ==================================

    def refresh_vehicles(self):

        for widget in self.table.winfo_children():
            widget.destroy()

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            search = self.search_var.get().strip().upper()
            cursor.execute("""
                SELECT
                    s.id AS session_id,
                    v.plate_number,
                    v.vehicle_type,
                    p.space_code,
                    s.entry_time
                FROM parking_sessions s
                JOIN vehicles v
                    ON v.id = s.vehicle_id
                JOIN parking_spaces p
                    ON p.id = s.space_id
                WHERE s.status = 'inside'
                AND UPPER(v.plate_number) LIKE %s
                ORDER BY s.id DESC
            """, (f"%{search}%",))
            vehicles = cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

        # Entetes

        header = ctk.CTkFrame(
            self.table,
            fg_color="transparent"
        )
        header.pack(fill="x", pady=10)

        columns = [
            ("Matricule", 1.3),
            ("Type", 0.8),
            ("Place", 0.7),
            ("Heure entrée", 1.4),
            ("Durée", 1.0),
            ("Action", 1.0)
        ]

        for name, weight in columns:
            ctk.CTkLabel(
                header,
                text=name,
                font=("Arial", 12, "bold"),
                text_color=COLOR_PRIMARY
            ).pack(
                side="left",
                expand=True,
                fill="x"
            )

        # Lignes

        for vehicle in vehicles:

            row = ctk.CTkFrame(
                self.table,
                fg_color=COLOR_ROW,
                corner_radius=8
            )

            row.pack(fill="x", pady=4)

            entry_time = vehicle["entry_time"]
            entry = (
                entry_time
                if isinstance(entry_time, datetime)
                else datetime.fromisoformat(entry_time)
            )

            elapsed = max(
                0,
                int((datetime.now() - entry).total_seconds() // 60)
            )

            hours = elapsed // 60
            minutes = elapsed % 60

            duration = f"{hours}h {minutes}min"

            values = [
                vehicle["plate_number"],
                vehicle["vehicle_type"],
                vehicle["space_code"],
                entry.strftime("%d/%m/%Y %H:%M"),
                duration
            ]

            for value in values:
                ctk.CTkLabel(
                    row,
                    text=str(value),
                    text_color=COLOR_TEXT,
                    font=("Arial", 11)
                ).pack(
                    side="left",
                    expand=True,
                    fill="x",
                    padx=3,
                    pady=12
                )

            ctk.CTkButton(
                row,
                text="Sortir",
                width=75,
                fg_color=COLOR_DANGER,
                hover_color="#B91C1C",
                command=lambda plate=vehicle["plate_number"]:
                    self.process_exit(plate)
            ).pack(
                side="left",
                padx=8,
                pady=5
            )

        if not vehicles:
            ctk.CTkLabel(
                self.table,
                text="Aucun véhicule présent.",
                text_color=COLOR_SECONDARY
            ).pack(pady=30)

    # ==================================
    # CALCUL DU TARIF
    # ==================================

    def calculate_price(self, duration_minutes):
        return calculate_parking_amount(duration_minutes)

    # ==================================
    # SORTIE ET PAIEMENT
    # ==================================

    def process_exit(self, plate):
        try:
            quote = get_exit_quote(plate)
            payment_methods = get_payment_settings()["payment_methods"]
        except VehicleNotParkedError as error:
            messagebox.showwarning("Introuvable", str(error))
            return
        except (DatabaseError, RuntimeError, ValueError) as error:
            messagebox.showerror("Erreur", str(error))
            return

        hours = quote["duration_minutes"] // 60
        minutes = quote["duration_minutes"] % 60
        payment_method = choose_payment_method(
            self,
            payment_methods,
            "Confirmation de sortie",
            f"Matricule : {quote['plate_number']}\n"
            f"Place : {quote['space_code']}\n"
            f"Durée : {hours}h {minutes}min\n"
            f"Montant : {quote['amount']:.2f} DT",
        )
        if payment_method is None:
            return

        try:
            result = register_vehicle_exit(
                quote["plate_number"],
                payment_method=payment_method,
                exit_time=quote["exit_time"],
            )
        except VehicleNotParkedError as error:
            messagebox.showwarning("Introuvable", str(error))
            return
        except (DatabaseError, RuntimeError, ValueError) as error:
            messagebox.showerror("Erreur", str(error))
            return

        hours = result["duration_minutes"] // 60
        minutes = result["duration_minutes"] % 60
        messagebox.showinfo(
            "Sortie enregistrée",
            f"Véhicule : {result['plate_number']}\n"
            f"Durée : {hours}h {minutes}min\n"
            f"Payé : {result['amount']:.2f} DT\n"
            "La place est maintenant libre."
        )
        self.refresh_vehicles()

    # ==================================
    # ACTUALISATION AUTOMATIQUE
    # ==================================

    def auto_refresh(self):

        if self.winfo_exists():
            self.refresh_vehicles()
            self.after(30000, self.auto_refresh)
