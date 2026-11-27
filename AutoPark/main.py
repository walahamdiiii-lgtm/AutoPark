"""Interface principale d'AutoPark."""

import customtkinter as ctk
from PIL import Image

from config import (
    APP_NAME,
    APP_VERSION,
    COLOR_BACKGROUND,
    COLOR_CARD,
    COLOR_DANGER,
    COLOR_PRIMARY,
    COLOR_SECONDARY,
    COLOR_SIDEBAR,
    COLOR_SUCCESS,
    COLOR_TEXT,
    LOGO_PATH,
    THEME,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)
from database import (
    get_dashboard_stats,
    get_recent_sessions,
    initialize_database,
)
from modules.cameras import CamerasPage
from modules.history import HistoryPage
from modules.parking import ParkingPage
from modules.payments import PaymentsPage
from modules.settings import SettingsPage
from modules.vehicles import VehiclesPage


class AutoParkApp(ctk.CTk):
    """Fenetre principale avec tableau de bord AutoPark."""

    def __init__(self):
        super().__init__()

        initialize_database()

        self.title(f"{APP_NAME} - Gestion intelligente du parking")
        self.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.minsize(1050, 650)

        ctk.set_appearance_mode(THEME)
        ctk.set_default_color_theme("blue")
        self.configure(fg_color=COLOR_BACKGROUND)

        self.create_sidebar()
        self.create_main_area()
        self.show_dashboard()

    def create_sidebar(self):
        self.sidebar = ctk.CTkFrame(
            self,
            width=220,
            corner_radius=0,
            fg_color=COLOR_SIDEBAR,
        )
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        with Image.open(LOGO_PATH) as logo_file:
            logo_image = logo_file.convert("RGBA")
        self.logo_image = ctk.CTkImage(
            light_image=logo_image,
            dark_image=logo_image,
            size=(190, 128),
        )
        ctk.CTkLabel(
            self.sidebar,
            text="",
            image=self.logo_image,
            fg_color="#FFFFFF",
            corner_radius=8,
        ).pack(padx=15, pady=(20, 25))

        menus = [
            ("📊 Dashboard", self.show_dashboard),
            ("🚘 Véhicules", self.show_vehicles),
            ("🅿 Emplacements", self.show_parking),
            ("📷 Caméras", self.show_cameras),
            ("💳 Paiements", self.show_payments),
            ("📋 Historique", self.show_history),
            ("⚙ Paramètres", self.show_settings),
        ]

        for title, command in menus:
            ctk.CTkButton(
                self.sidebar,
                text=title,
                height=43,
                anchor="w",
                fg_color="transparent",
                hover_color=COLOR_CARD,
                text_color=COLOR_TEXT,
                font=("Arial", 14),
                command=command,
            ).pack(fill="x", padx=12, pady=5)

        ctk.CTkLabel(
            self.sidebar,
            text=f"Version {APP_VERSION}",
            text_color=COLOR_SECONDARY,
        ).pack(side="bottom", pady=20)

    def create_main_area(self):
        self.main_area = ctk.CTkFrame(
            self,
            fg_color=COLOR_BACKGROUND,
            corner_radius=0,
        )
        self.main_area.pack(side="right", fill="both", expand=True)

    def clear_page(self):
        for widget in self.main_area.winfo_children():
            widget.destroy()

    def show_dashboard(self):
        self.clear_page()
        stats = get_dashboard_stats()

        header = ctk.CTkFrame(self.main_area, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(25, 20))

        ctk.CTkLabel(
            header,
            text="Dashboard",
            font=("Arial", 28, "bold"),
            text_color=COLOR_TEXT,
        ).pack(side="left")

        ctk.CTkButton(
            header,
            text="↻ Actualiser",
            width=120,
            fg_color=COLOR_PRIMARY,
            hover_color="#EA580C",
            command=self.show_dashboard,
        ).pack(side="right")

        cards = ctk.CTkFrame(self.main_area, fg_color="transparent")
        cards.pack(fill="x", padx=20)

        self.create_stat_card(
            cards, "Places totales", stats["total"], "#3B82F6"
        )
        self.create_stat_card(
            cards, "Places occupées", stats["occupied"], COLOR_DANGER
        )
        self.create_stat_card(
            cards, "Places disponibles", stats["available"], COLOR_SUCCESS
        )
        self.create_stat_card(
            cards, "Véhicules présents", stats["active"], COLOR_PRIMARY
        )

        revenue_frame = ctk.CTkFrame(
            self.main_area,
            fg_color=COLOR_CARD,
            corner_radius=12,
        )
        revenue_frame.pack(fill="x", padx=30, pady=20)

        ctk.CTkLabel(
            revenue_frame,
            text="💰 Recettes du jour",
            font=("Arial", 16, "bold"),
            text_color=COLOR_TEXT,
        ).pack(anchor="w", padx=20, pady=(15, 5))

        ctk.CTkLabel(
            revenue_frame,
            text=f'{stats["revenue"]:.2f} DT',
            font=("Arial", 30, "bold"),
            text_color=COLOR_SUCCESS,
        ).pack(anchor="w", padx=20, pady=(0, 15))

        ctk.CTkLabel(
            self.main_area,
            text="Derniers mouvements",
            font=("Arial", 20, "bold"),
            text_color=COLOR_TEXT,
        ).pack(anchor="w", padx=30, pady=(10, 10))

        table = ctk.CTkFrame(
            self.main_area,
            fg_color=COLOR_CARD,
            corner_radius=12,
        )
        table.pack(fill="both", expand=True, padx=30, pady=(0, 20))

        headings = ["Matricule", "Place", "Entrée", "Sortie", "Statut"]
        header_row = ctk.CTkFrame(table, fg_color="transparent")
        header_row.pack(fill="x", padx=10, pady=10)

        for heading in headings:
            ctk.CTkLabel(
                header_row,
                text=heading,
                font=("Arial", 12, "bold"),
                text_color=COLOR_PRIMARY,
            ).pack(side="left", expand=True, fill="x")

        sessions = get_recent_sessions()
        for session in sessions:
            row = ctk.CTkFrame(table, fg_color="transparent")
            row.pack(fill="x", padx=10, pady=5)

            values = [
                session["plate_number"],
                session["space_code"],
                session["entry_time"],
                session["exit_time"] or "--",
                session["status"],
            ]
            for value in values:
                ctk.CTkLabel(
                    row,
                    text=str(value),
                    font=("Arial", 12),
                    text_color=COLOR_TEXT,
                ).pack(side="left", expand=True, fill="x")

        if not sessions:
            ctk.CTkLabel(
                table,
                text="Aucun véhicule enregistré pour le moment.",
                text_color=COLOR_SECONDARY,
            ).pack(pady=30)

    def show_vehicles(self):
        self.clear_page()
        VehiclesPage(self.main_area)

    def show_parking(self):
        self.clear_page()
        ParkingPage(self.main_area)

    def show_payments(self):
        self.clear_page()
        PaymentsPage(self.main_area)

    def show_cameras(self):
        self.clear_page()
        CamerasPage(self.main_area)

    def show_history(self):
        self.clear_page()
        HistoryPage(self.main_area)

    def show_settings(self):
        self.clear_page()
        SettingsPage(self.main_area)

    def create_stat_card(self, parent, title, value, color):
        card = ctk.CTkFrame(
            parent,
            fg_color=COLOR_CARD,
            corner_radius=12,
            height=115,
        )
        card.pack(side="left", fill="both", expand=True, padx=8, pady=5)

        ctk.CTkLabel(
            card,
            text=title,
            font=("Arial", 12),
            text_color=COLOR_SECONDARY,
        ).pack(anchor="w", padx=15, pady=(18, 5))

        ctk.CTkLabel(
            card,
            text=str(value),
            font=("Arial", 27, "bold"),
            text_color=color,
        ).pack(anchor="w", padx=15)

if __name__ == "__main__":
    app = AutoParkApp()
    app.mainloop()
