"""Acces a la base MariaDB d'AutoPark (XAMPP)."""

import json
import math
import re
from contextlib import closing
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation

import mysql.connector

from config import (
    EXTRA_HOUR,
    FIRST_30_MINUTES,
    FIRST_HOUR,
    MYSQL_DATABASE,
    MYSQL_HOST,
    MYSQL_PASSWORD,
    MYSQL_PORT,
    MYSQL_USER,
    PAYMENT_METHODS,
    FIRST_30_MINUTES,
    FIRST_HOUR,
    EXTRA_HOUR,
)


DatabaseError = mysql.connector.Error


def _connect_server():
    return mysql.connector.connect(
        host=MYSQL_HOST,
        port=MYSQL_PORT,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        charset="utf8mb4",
        connection_timeout=5,
    )


def get_connection():
    """Ouvre une connexion à la base AutoPark de XAMPP."""
    return mysql.connector.connect(
        host=MYSQL_HOST,
        port=MYSQL_PORT,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        database=MYSQL_DATABASE,
        charset="utf8mb4",
        connection_timeout=5,
    )


class VehicleAlreadyParkedError(ValueError):
    """Le véhicule possède déjà une session de stationnement active."""


class ParkingFullError(ValueError):
    """Aucune place libre ne peut être attribuée."""


class VehicleNotParkedError(ValueError):
    """Le véhicule ne possède aucune session de stationnement active."""


def is_vehicle_active(plate_number):
    plate_number = plate_number.strip().upper()
    with closing(get_connection()) as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                SELECT 1
                FROM vehicles v
                JOIN parking_sessions s ON s.vehicle_id = v.id
                WHERE v.plate_number = %s AND s.status = 'inside'
                LIMIT 1
                """,
                (plate_number,),
            )
            return cursor.fetchone() is not None
        finally:
            cursor.close()


def register_vehicle_entry(
    plate_number,
    vehicle_type="Voiture",
    camera_type="Manuel",
    confidence=1.0,
    event_type="ENTREE_MANUELLE",
):
    """Enregistre une entrée, attribue une place et ajoute son événement."""
    plate_number = plate_number.strip().upper()
    if not plate_number:
        raise ValueError("Veuillez saisir un matricule.")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()
        cursor.execute(
            "SELECT id FROM vehicles WHERE plate_number = %s FOR UPDATE",
            (plate_number,),
        )
        vehicle = cursor.fetchone()

        if vehicle:
            cursor.execute(
                """
                SELECT 1 FROM parking_sessions
                WHERE vehicle_id = %s AND status = 'inside'
                LIMIT 1 FOR UPDATE
                """,
                (vehicle["id"],),
            )
            if cursor.fetchone():
                raise VehicleAlreadyParkedError(
                    "Ce véhicule est déjà dans le parking."
                )

        cursor.execute(
            """
            SELECT id, space_code FROM parking_spaces
            WHERE status = 'Libre'
            ORDER BY id
            LIMIT 1 FOR UPDATE
            """
        )
        space = cursor.fetchone()
        if not space:
            raise ParkingFullError("Aucune place disponible.")

        if vehicle:
            vehicle_id = vehicle["id"]
        else:
            cursor.execute(
                """
                INSERT INTO vehicles (plate_number, vehicle_type)
                VALUES (%s, %s)
                """,
                (plate_number, vehicle_type),
            )
            vehicle_id = cursor.lastrowid

        entry_time = datetime.now().replace(microsecond=0)
        cursor.execute(
            """
            INSERT INTO parking_sessions
                (vehicle_id, space_id, entry_time, status, amount)
            VALUES (%s, %s, %s, 'inside', 0)
            """,
            (vehicle_id, space["id"], entry_time),
        )
        cursor.execute(
            """
            UPDATE parking_spaces
            SET status = 'Occupée'
            WHERE id = %s AND status = 'Libre'
            """,
            (space["id"],),
        )
        if cursor.rowcount != 1:
            raise RuntimeError("La place sélectionnée n'est plus libre.")

        cursor.execute(
            """
            INSERT INTO camera_events
                (camera_type, plate_number, event_type, confidence)
            VALUES (%s, %s, %s, %s)
            """,
            (camera_type, plate_number, event_type, confidence),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()

    return {
        "plate_number": plate_number,
        "space_code": space["space_code"],
        "entry_time": entry_time.isoformat(timespec="seconds"),
    }


def calculate_parking_amount(duration_minutes):
    """Calcule le tarif avec les mêmes paliers que la page Véhicules."""
    settings = get_payment_settings()
    if duration_minutes <= 30:
        return settings["first_30_minutes"]
    if duration_minutes <= 60:
        return settings["first_hour"]

    extra_hours = math.ceil((duration_minutes - 60) / 60)
    return settings["first_hour"] + extra_hours * settings["extra_hour"]


def get_payment_settings():
    """Retourne les tarifs et moyens de paiement configurés."""
    with closing(get_connection()) as conn:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("""
                SELECT first_30_minutes, first_hour, extra_hour,
                       payment_methods
                FROM payment_settings
                WHERE id = 1
            """)
            settings = cursor.fetchone()
        finally:
            cursor.close()

    if settings is None:
        raise RuntimeError("Les paramètres de paiement ne sont pas initialisés.")
    methods = json.loads(settings["payment_methods"])
    if (
        not isinstance(methods, list)
        or not methods
        or any(not isinstance(method, str) or not method.strip()
               for method in methods)
    ):
        raise RuntimeError("La liste des moyens de paiement est invalide.")
    settings["payment_methods"] = methods
    return settings


def save_payment_settings(first_30_minutes, first_hour, extra_hour,
                          payment_methods):
    """Valide et enregistre les tarifs ainsi que les modes acceptés."""
    prices = {}
    for key, value in (
        ("first_30_minutes", first_30_minutes),
        ("first_hour", first_hour),
        ("extra_hour", extra_hour),
    ):
        try:
            amount = Decimal(str(value))
        except (InvalidOperation, ValueError):
            raise ValueError("Les tarifs doivent être des montants valides.")
        if not amount.is_finite() or amount < 0 or amount > Decimal("9999999.999"):
            raise ValueError("Chaque tarif doit être compris entre 0 et 9999999.999.")
        prices[key] = amount.quantize(
            Decimal("0.001"), rounding=ROUND_HALF_UP
        )

    methods = []
    for method in payment_methods:
        method = method.strip()
        if not method:
            continue
        if len(method) > 30:
            raise ValueError("Chaque moyen de paiement doit faire 30 caractères maximum.")
        if method not in methods:
            methods.append(method)
    if not methods:
        raise ValueError("Ajoutez au moins un moyen de paiement.")

    with closing(get_connection()) as conn:
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT 1 FROM payment_settings WHERE id = 1")
            if cursor.fetchone() is None:
                raise RuntimeError(
                    "Les paramètres de paiement ne sont pas initialisés."
                )
            cursor.execute("""
                UPDATE payment_settings
                SET first_30_minutes = %s,
                    first_hour = %s,
                    extra_hour = %s,
                    payment_methods = %s
                WHERE id = 1
            """, (
                prices["first_30_minutes"],
                prices["first_hour"],
                prices["extra_hour"],
                json.dumps(methods, ensure_ascii=False),
            ))
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()


def _get_exit_session(cursor, plate_number, lock=False):
    query = """
        SELECT
            s.id AS session_id,
            s.entry_time,
            s.space_id,
            p.space_code,
            v.plate_number
        FROM parking_sessions s
        JOIN vehicles v ON v.id = s.vehicle_id
        JOIN parking_spaces p ON p.id = s.space_id
        WHERE UPPER(v.plate_number) = %s
          AND s.status = 'inside'
        ORDER BY s.entry_time DESC
        LIMIT 1
    """
    if lock:
        query += " FOR UPDATE"
    cursor.execute(query, (plate_number,))
    session = cursor.fetchone()

    if session is None:
        raise VehicleNotParkedError(
            "Aucune session active pour ce véhicule."
        )
    return session


def _build_exit_quote(session, exit_time):
    exit_time = exit_time.replace(microsecond=0)
    entry_time = session["entry_time"]
    if isinstance(entry_time, str):
        entry_time = datetime.fromisoformat(entry_time)

    duration_minutes = max(
        0,
        math.ceil((exit_time - entry_time).total_seconds() / 60),
    )
    return {
        "session_id": session["session_id"],
        "plate_number": session["plate_number"],
        "space_id": session["space_id"],
        "space_code": session["space_code"],
        "entry_time": entry_time.isoformat(timespec="seconds"),
        "exit_time": exit_time.isoformat(timespec="seconds"),
        "duration_minutes": duration_minutes,
        "amount": calculate_parking_amount(duration_minutes),
    }


def get_exit_quote(plate_number):
    """Prépare le montant et la durée d'une sortie sans modifier la base."""
    plate_number = plate_number.strip().upper()
    if not plate_number:
        raise ValueError("Veuillez saisir un matricule.")

    with closing(get_connection()) as conn:
        cursor = conn.cursor(dictionary=True)
        try:
            session = _get_exit_session(cursor, plate_number)
            return _build_exit_quote(session, datetime.now())
        finally:
            cursor.close()


def register_vehicle_exit(
    plate_number,
    payment_method="Espèces",
    camera_type="Manuel",
    confidence=1.0,
    event_type="SORTIE_MANUELLE",
    exit_time=None,
):
    """Clôture une session, libère sa place et enregistre le paiement."""
    plate_number = plate_number.strip().upper()
    if not plate_number:
        raise ValueError("Veuillez saisir un matricule.")

    if exit_time is None:
        recorded_exit_time = datetime.now()
    elif isinstance(exit_time, datetime):
        recorded_exit_time = exit_time
    elif isinstance(exit_time, str):
        recorded_exit_time = datetime.fromisoformat(exit_time)
    else:
        raise ValueError("Heure de sortie invalide.")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()
        session = _get_exit_session(cursor, plate_number, lock=True)
        quote = _build_exit_quote(session, recorded_exit_time)

        cursor.execute(
            """
            UPDATE parking_sessions
            SET exit_time = %s,
                duration_minutes = %s,
                amount = %s,
                status = 'exited'
            WHERE id = %s AND status = 'inside'
            """,
            (
                quote["exit_time"],
                quote["duration_minutes"],
                quote["amount"],
                quote["session_id"],
            ),
        )
        if cursor.rowcount != 1:
            raise VehicleNotParkedError("La session n'est plus active.")

        cursor.execute(
            """
            UPDATE parking_spaces
            SET status = 'Libre'
            WHERE id = %s AND status = 'Occupée'
            """,
            (quote["space_id"],),
        )
        if cursor.rowcount != 1:
            raise RuntimeError(
                "Impossible de libérer l'emplacement du véhicule."
            )

        cursor.execute(
            """
            INSERT INTO payments
                (session_id, amount, payment_method, payment_status, payment_date)
            VALUES (%s, %s, %s, 'paid', %s)
            """,
            (
                quote["session_id"],
                quote["amount"],
                payment_method,
                quote["exit_time"],
            ),
        )
        cursor.execute(
            """
            INSERT INTO camera_events
                (camera_type, plate_number, event_type, confidence)
            VALUES (%s, %s, %s, %s)
            """,
            (camera_type, plate_number, event_type, confidence),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()

    return quote


def _ensure_column(cursor, table, column, definition):
    cursor.execute(f"SHOW COLUMNS FROM `{table}`")
    columns = {row["Field"] for row in cursor.fetchall()}
    if column not in columns:
        cursor.execute(
            f"ALTER TABLE `{table}` ADD COLUMN `{column}` {definition}"
        )


def initialize_database():
    """Crée ou complète le schéma MySQL sans importer la base SQLite."""
    if not re.fullmatch(r"[A-Za-z0-9_]+", MYSQL_DATABASE):
        raise ValueError("Nom de base MySQL invalide.")

    server = _connect_server()
    server_cursor = server.cursor()
    try:
        server_cursor.execute(
            f"CREATE DATABASE IF NOT EXISTS `{MYSQL_DATABASE}` "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
        server.commit()
    finally:
        server_cursor.close()
        server.close()

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS vehicles (
                id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                plate_number VARCHAR(30) NOT NULL UNIQUE,
                vehicle_type VARCHAR(50) DEFAULT 'Voiture',
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS parking_spaces (
                id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                space_code VARCHAR(20) NOT NULL UNIQUE,
                status VARCHAR(20) NOT NULL DEFAULT 'Libre',
                floor VARCHAR(20) NOT NULL DEFAULT 'RDC'
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS parking_sessions (
                id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                vehicle_id INT NOT NULL,
                space_id INT NULL,
                entry_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                exit_time DATETIME NULL,
                duration_minutes INT NOT NULL DEFAULT 0,
                amount DECIMAL(10, 3) NOT NULL DEFAULT 0,
                status ENUM('inside', 'exited') NOT NULL DEFAULT 'inside',
                INDEX (vehicle_id),
                CONSTRAINT fk_smartpark_vehicle
                    FOREIGN KEY (vehicle_id) REFERENCES vehicles(id),
                CONSTRAINT fk_smartpark_space
                    FOREIGN KEY (space_id) REFERENCES parking_spaces(id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS payments (
                id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                session_id INT NOT NULL,
                amount DECIMAL(10, 3) NOT NULL,
                payment_method VARCHAR(30) DEFAULT 'Espèces',
                payment_status ENUM('pending', 'paid') NOT NULL DEFAULT 'paid',
                payment_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                INDEX (session_id),
                CONSTRAINT fk_smartpark_payment_session
                    FOREIGN KEY (session_id) REFERENCES parking_sessions(id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS payment_settings (
                id TINYINT NOT NULL PRIMARY KEY,
                first_30_minutes DECIMAL(10, 3) NOT NULL,
                first_hour DECIMAL(10, 3) NOT NULL,
                extra_hour DECIMAL(10, 3) NOT NULL,
                payment_methods TEXT NOT NULL
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        cursor.execute("""
            INSERT IGNORE INTO payment_settings
                (id, first_30_minutes, first_hour, extra_hour, payment_methods)
            VALUES (1, %s, %s, %s, %s)
        """, (
            FIRST_30_MINUTES,
            FIRST_HOUR,
            EXTRA_HOUR,
            json.dumps(PAYMENT_METHODS, ensure_ascii=False),
        ))
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS camera_events (
                id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                camera_type VARCHAR(50) NOT NULL,
                plate_number VARCHAR(30) NULL,
                event_type VARCHAR(50) NOT NULL,
                event_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                confidence DECIMAL(6, 4) NOT NULL DEFAULT 0
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)

        _ensure_column(
            cursor,
            "parking_sessions",
            "space_id",
            "INT NULL",
        )
        _ensure_column(
            cursor,
            "parking_sessions",
            "amount",
            "DECIMAL(10, 3) NOT NULL DEFAULT 0",
        )
        _ensure_column(
            cursor,
            "payments",
            "payment_status",
            "ENUM('pending', 'paid') NOT NULL DEFAULT 'paid'",
        )
        _ensure_column(
            cursor,
            "payments",
            "payment_date",
            "DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP",
        )

        cursor.execute(
            """
            SELECT COUNT(*) AS total
            FROM information_schema.KEY_COLUMN_USAGE
            WHERE CONSTRAINT_SCHEMA = %s
              AND TABLE_NAME = 'parking_sessions'
              AND CONSTRAINT_NAME = 'fk_smartpark_space'
            """,
            (MYSQL_DATABASE,),
        )
        if cursor.fetchone()["total"] == 0:
            cursor.execute("""
                ALTER TABLE parking_sessions
                ADD CONSTRAINT fk_smartpark_space
                FOREIGN KEY (space_id) REFERENCES parking_spaces(id)
            """)

        cursor.executemany(
            """
            INSERT IGNORE INTO parking_spaces (space_code, status, floor)
            VALUES (%s, 'Libre', 'RDC')
            """,
            [(f"A{i:02d}",) for i in range(1, 51)],
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()

    print("Base de données AutoPark XAMPP initialisée !")


def get_dashboard_stats():
    """Retourne les statistiques courantes du tableau de bord."""
    with closing(get_connection()) as conn:
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT COUNT(*) FROM parking_spaces")
            total = cursor.fetchone()[0]
            cursor.execute(
                "SELECT COUNT(*) FROM parking_spaces WHERE status = 'Occupée'"
            )
            occupied = cursor.fetchone()[0]
            cursor.execute(
                "SELECT COUNT(*) FROM parking_sessions WHERE status = 'inside'"
            )
            active = cursor.fetchone()[0]
            cursor.execute("""
                SELECT COALESCE(SUM(amount), 0)
                FROM payments
                WHERE payment_status = 'paid'
                  AND DATE(payment_date) = CURDATE()
            """)
            revenue = cursor.fetchone()[0]
        finally:
            cursor.close()

    return {
        "total": total,
        "occupied": occupied,
        "available": total - occupied,
        "active": active,
        "revenue": revenue,
    }


def get_recent_sessions(limit=10):
    """Retourne les dernières sessions de stationnement."""
    with closing(get_connection()) as conn:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("""
                SELECT
                    v.plate_number,
                    p.space_code,
                    s.entry_time,
                    s.exit_time,
                    CASE
                        WHEN s.status = 'inside' THEN 'En cours'
                        ELSE 'Terminée'
                    END AS status
                FROM parking_sessions s
                JOIN vehicles v ON v.id = s.vehicle_id
                JOIN parking_spaces p ON p.id = s.space_id
                ORDER BY s.id DESC
                LIMIT %s
            """, (limit,))
            return cursor.fetchall()
        finally:
            cursor.close()


def get_parking_history():
    """Retourne les sessions de stationnement et leurs paiements associés."""
    with closing(get_connection()) as conn:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("""
                SELECT
                    s.id AS session_id,
                    v.plate_number,
                    p.space_code,
                    s.entry_time,
                    s.exit_time,
                    s.duration_minutes,
                    s.amount,
                    s.status AS session_status,
                    pay.payment_status,
                    pay.payment_method
                FROM parking_sessions s
                JOIN vehicles v ON v.id = s.vehicle_id
                LEFT JOIN parking_spaces p ON p.id = s.space_id
                LEFT JOIN payments pay ON pay.session_id = s.id
                ORDER BY s.id DESC
            """)
            return cursor.fetchall()
        finally:
            cursor.close()


if __name__ == "__main__":
    initialize_database()
