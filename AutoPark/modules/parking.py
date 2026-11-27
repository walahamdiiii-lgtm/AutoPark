
import customtkinter as ctk
from datetime import datetime

from database import get_connection

from config import (
    COLOR_BACKGROUND,
    COLOR_CARD,
    COLOR_PRIMARY,
    COLOR_SUCCESS,
    COLOR_DANGER,
    COLOR_TEXT,
    COLOR_SECONDARY
)


class ParkingPage(ctk.CTkFrame):

    def __init__(self, parent):
        super().__init__(parent, fg_color=COLOR_BACKGROUND)

        self.pack(fill="both", expand=True)

        self.create_interface()
        self.refresh_parking()

        self.after(10000, self.auto_refresh)

    # =================================
    # INTERFACE
    # =================================

    def create_interface(self):

        header = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )
        header.pack(fill="x", padx=25, pady=20)

        ctk.CTkLabel(
            header,
            text="Plan du parking",
            font=("Arial", 27, "bold"),
            text_color=COLOR_TEXT
        ).pack(side="left")

        ctk.CTkButton(
            header,
            text="↻ Actualiser",
            fg_color=COLOR_PRIMARY,
            command=self.refresh_parking
        ).pack(side="right")

        # STATISTIQUES

        self.stats_frame = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )
        self.stats_frame.pack(fill="x", padx=20, pady=5)

        self.total_label = self.create_stat(
            self.stats_frame,
            "Total des places",
            "0",
            "#3B82F6"
        )

        self.available_label = self.create_stat(
            self.stats_frame,
            "Places libres",
            "0",
            COLOR_SUCCESS
        )

        self.occupied_label = self.create_stat(
            self.stats_frame,
            "Places occupées",
            "0",
            COLOR_DANGER
        )

        # LEGENDE

        legend = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )
        legend.pack(fill="x", padx=30, pady=15)

        self.create_legend(
            legend,
            COLOR_SUCCESS,
            "Libre"
        )

        self.create_legend(
            legend,
            COLOR_DANGER,
            "Occupée"
        )

        # GRILLE DES PLACES

        self.grid_frame = ctk.CTkScrollableFrame(
            self,
            fg_color=COLOR_CARD,
            corner_radius=12
        )

        self.grid_frame.pack(
            fill="both",
            expand=True,
            padx=25,
            pady=(0, 20)
        )

        # 5 colonnes

        for column in range(5):
            self.grid_frame.grid_columnconfigure(
                column,
                weight=1
            )

    # =================================
    # CARTE STATISTIQUE
    # =================================

    def create_stat(self, parent, title, value, color):

        card = ctk.CTkFrame(
            parent,
            fg_color=COLOR_CARD,
            corner_radius=12,
            height=90
        )

        card.pack(
            side="left",
            fill="both",
            expand=True,
            padx=7
        )

        ctk.CTkLabel(
            card,
            text=title,
            font=("Arial", 12),
            text_color=COLOR_SECONDARY
        ).pack(pady=(12, 2))

        label = ctk.CTkLabel(
            card,
            text=value,
            font=("Arial", 25, "bold"),
            text_color=color
        )

        label.pack(pady=(0, 10))

        return label

    # =================================
    # LEGENDE
    # =================================

    def create_legend(self, parent, color, text):

        item = ctk.CTkFrame(
            parent,
            fg_color="transparent"
        )

        item.pack(side="left", padx=15)

        ctk.CTkLabel(
            item,
            text="●",
            text_color=color,
            font=("Arial", 20)
        ).pack(side="left")

        ctk.CTkLabel(
            item,
            text=text,
            text_color=COLOR_TEXT
        ).pack(side="left", padx=5)

    # =================================
    # RECUPERATION DES DONNEES
    # =================================

    def get_parking_data(self):

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("""
                SELECT
                    p.id,
                    p.space_code,
                    p.status,
                    v.plate_number,
                    s.entry_time,
                    s.id AS session_id
                FROM parking_spaces p
                LEFT JOIN parking_sessions s
                    ON s.space_id = p.id
                    AND s.status = 'inside'
                LEFT JOIN vehicles v
                    ON v.id = s.vehicle_id
                ORDER BY p.id ASC
            """)
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    # =================================
    # ACTUALISATION DU PARKING
    # =================================

    def refresh_parking(self):

        if not self.winfo_exists():
            return

        for widget in self.grid_frame.winfo_children():
            widget.destroy()

        spaces = self.get_parking_data()

        total = len(spaces)

        occupied = sum(
            1 for space in spaces
            if space["status"] == "Occupée"
        )

        available = total - occupied

        self.total_label.configure(text=str(total))
        self.occupied_label.configure(text=str(occupied))
        self.available_label.configure(text=str(available))

        # CREATION DES CARTES

        for index, space in enumerate(spaces):

            is_occupied = space["status"] == "Occupée"

            if is_occupied:
                self.create_space_card(
                    index,
                    space,
                    occupied=True
                )
            else:
                self.create_space_card(
                    index,
                    space,
                    occupied=False
                )

    # =================================
    # CARTE D'UNE PLACE
    # =================================

    def create_space_card(self, index, space, occupied):

        if occupied:
            background = "#7F1D1D"
            status_color = "#FCA5A5"
            status_text = "OCCUPÉE"
        else:
            background = "#14532D"
            status_color = "#86EFAC"
            status_text = "LIBRE"

        card = ctk.CTkFrame(
            self.grid_frame,
            fg_color=background,
            corner_radius=10,
            height=125
        )

        row = index // 5
        column = index % 5

        card.grid(
            row=row,
            column=column,
            padx=7,
            pady=7,
            sticky="nsew"
        )

        card.pack_propagate(False)

        # NOM DE LA PLACE

        ctk.CTkLabel(
            card,
            text=f"🅿 {space['space_code']}",
            font=("Arial", 17, "bold"),
            text_color="white"
        ).pack(pady=(10, 4))

        # STATUT

        ctk.CTkLabel(
            card,
            text=status_text,
            font=("Arial", 11, "bold"),
            text_color=status_color
        ).pack(pady=2)

        if occupied:

            plate = space["plate_number"] or "Inconnu"

            ctk.CTkLabel(
                card,
                text=plate,
                font=("Arial", 12, "bold"),
                text_color="white"
            ).pack(pady=3)

            entry_time = space["entry_time"]

            if entry_time:
                entry = (
                    entry_time
                    if isinstance(entry_time, datetime)
                    else datetime.fromisoformat(entry_time)
                )

                elapsed = max(
                    0,
                    int(
                        (datetime.now() - entry).total_seconds() // 60
                    )
                )

                duration = (
                    f"{elapsed // 60}h "
                    f"{elapsed % 60}min"
                )

                ctk.CTkLabel(
                    card,
                    text=f"Durée : {duration}",
                    font=("Arial", 10),
                    text_color="#FDE68A"
                ).pack(pady=2)

        else:

            ctk.CTkLabel(
                card,
                text="Disponible",
                font=("Arial", 11),
                text_color="white"
            ).pack(pady=5)

    # =================================
    # ACTUALISATION AUTOMATIQUE
    # =================================

    def auto_refresh(self):

        if self.winfo_exists():
            self.refresh_parking()
            self.after(10000, self.auto_refresh)
