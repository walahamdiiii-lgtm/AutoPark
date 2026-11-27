
from database import get_connection
from decimal import Decimal, ROUND_HALF_UP
import math


def register_entry(plate_number):
    """Register a vehicle entering the parking."""

    plate_number = plate_number.strip().upper()

    if not plate_number:
        raise ValueError("Plate number cannot be empty")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        conn.start_transaction()

        # Find or create vehicle
        cursor.execute(
            "SELECT id FROM vehicles WHERE plate_number = %s",
            (plate_number,)
        )
        vehicle = cursor.fetchone()

        if vehicle is None:
            cursor.execute(
                "INSERT INTO vehicles (plate_number) VALUES (%s)",
                (plate_number,)
            )
            vehicle_id = cursor.lastrowid
        else:
            vehicle_id = vehicle["id"]

        # Check for an existing active session
        cursor.execute(
            """
            SELECT id FROM parking_sessions
            WHERE vehicle_id = %s AND status = 'inside'
            LIMIT 1
            FOR UPDATE
            """,
            (vehicle_id,)
        )

        active_session = cursor.fetchone()

        if active_session:
            raise ValueError(
                "This vehicle is already inside the parking"
            )

        # Register entry
        cursor.execute(
            """
            INSERT INTO parking_sessions
            (vehicle_id, entry_time, status)
            VALUES (%s, NOW(), 'inside')
            """,
            (vehicle_id,)
        )

        session_id = cursor.lastrowid
        conn.commit()

        return {
            "success": True,
            "session_id": session_id,
            "plate": plate_number,
            "message": "Vehicle entry registered"
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()


def register_exit(plate_number, hourly_rate):
    """Register vehicle exit and calculate parking fee."""

    plate_number = plate_number.strip().upper()
    rate = Decimal(str(hourly_rate))

    if not plate_number:
        raise ValueError("Plate number cannot be empty")

    if rate < 0:
        raise ValueError("Hourly rate cannot be negative")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        conn.start_transaction()

        # Find active parking session
        cursor.execute(
            """
            SELECT
                ps.id,
                ps.entry_time,
                v.id AS vehicle_id
            FROM parking_sessions ps
            JOIN vehicles v ON v.id = ps.vehicle_id
            WHERE v.plate_number = %s
            AND ps.status = 'inside'
            ORDER BY ps.entry_time DESC
            LIMIT 1
            FOR UPDATE
            """,
            (plate_number,)
        )

        session = cursor.fetchone()

        if session is None:
            raise ValueError(
                "No active parking session found"
            )

        # Calculate duration using MySQL server time
        cursor.execute(
            """
            SELECT
                NOW() AS exit_time,
                GREATEST(
                    0,
                    TIMESTAMPDIFF(
                        MINUTE, %s, NOW()
                    )
                ) AS duration
            """,
            (session["entry_time"],)
        )

        timing = cursor.fetchone()

        duration = int(timing["duration"])

        # Every started hour is charged as one hour.
        # Minimum charge: one hour.
        charged_hours = max(1, math.ceil(duration / 60))

        amount = (
            rate * Decimal(charged_hours)
        ).quantize(
            Decimal("0.001"),
            rounding=ROUND_HALF_UP
        )

        # Close parking session
        cursor.execute(
            """
            UPDATE parking_sessions
            SET exit_time = NOW(),
                duration_minutes = %s,
                status = 'exited'
            WHERE id = %s
            """,
            (duration, session["id"])
        )

        # Create payment as pending
        cursor.execute(
            """
            INSERT INTO payments
            (session_id, amount, payment_status)
            VALUES (%s, %s, 'pending')
            """,
            (session["id"], str(amount))
        )

        payment_id = cursor.lastrowid

        conn.commit()

        return {
            "success": True,
            "plate": plate_number,
            "duration_minutes": duration,
            "charged_hours": charged_hours,
            "amount": str(amount),
            "payment_id": payment_id,
            "payment_status": "pending"
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()


def get_parked_vehicles():
    """Return all vehicles currently inside."""

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT
                v.plate_number,
                ps.entry_time,
                ps.id AS session_id
            FROM parking_sessions ps
            JOIN vehicles v ON v.id = ps.vehicle_id
            WHERE ps.status = 'inside'
            ORDER BY ps.entry_time DESC
            """
        )

        return cursor.fetchall()

    finally:
        cursor.close()
        conn.close()
