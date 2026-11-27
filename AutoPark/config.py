"""Configuration centralisee d'AutoPark."""

import os
from pathlib import Path


APP_NAME = "AutoPark"
APP_VERSION = "1.0.0"
LOGO_PATH = Path(__file__).resolve().parent / "assets" / "autopark_logo.webp"

# Base de données XAMPP / MariaDB
MYSQL_HOST = os.getenv("SMARTPARK_DB_HOST", "127.0.0.1")
MYSQL_PORT = int(os.getenv("SMARTPARK_DB_PORT", "3306"))
MYSQL_DATABASE = os.getenv("SMARTPARK_DB_NAME", "smartpark_db")
MYSQL_USER = os.getenv("SMARTPARK_DB_USER", "root")
MYSQL_PASSWORD = os.getenv("SMARTPARK_DB_PASSWORD", "")

# Interface
WINDOW_WIDTH = 1250
WINDOW_HEIGHT = 780

THEME = "light"
COLOR_BACKGROUND = "#F5F5F0"
COLOR_SIDEBAR = "#E8E7E1"
COLOR_CARD = "#FFFFFF"
COLOR_ROW = "#EDF0F4"
COLOR_PRIMARY = "#C2410C"
COLOR_SUCCESS = "#15803D"
COLOR_DANGER = "#B91C1C"
COLOR_TEXT = "#1F2937"
COLOR_SECONDARY = "#64748B"

# Parking
PARKING_CAPACITY = 50

# TARIFICATION AUTOPARK (DT)
FREE_MINUTES = 0
FIRST_30_MINUTES = 1.0
FIRST_HOUR = 2.0
EXTRA_HOUR = 1.0
CURRENCY = "DT"

# Moyens de paiement
PAYMENT_METHODS = [
    "Espèces",
    "Carte bancaire",
    "Autre",
]

# Cameras
ENTRY_CAMERA = 0
EXIT_CAMERA = 0

# Reconnaissance
OCR_LANGUAGE = ["en"]
CONFIDENCE_THRESHOLD = 0.60
