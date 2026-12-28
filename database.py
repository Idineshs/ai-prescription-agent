# © 2026 Dinesan Salimkumar. All rights reserved for original contributions.
import sqlite3
from datetime import datetime
from typing import Any

DB_PATH = "simulation.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS medicines (
            medicine_id INTEGER PRIMARY KEY AUTOINCREMENT,
            brand_name TEXT NOT NULL,
            generic_name TEXT NOT NULL,
            strength TEXT NOT NULL,
            form TEXT NOT NULL,
            stock_available INTEGER NOT NULL CHECK(stock_available >= 0)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS prescriptions (
            prescription_id INTEGER PRIMARY KEY AUTOINCREMENT,
            token TEXT UNIQUE NOT NULL, patient_name TEXT NOT NULL,
            medicine_id INTEGER NOT NULL,
            dosage TEXT NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            start_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'SIMULATED',
            created_at TEXT NOT NULL,
            FOREIGN KEY (medicine_id) REFERENCES medicines (medicine_id)
        )
    """)

    # Seed sample medicines only if the table is empty
    count = cursor.execute("SELECT COUNT(*) FROM medicines").fetchone()[0]
    if count == 0:
        sample_medicines = [
            ("DemoBlue", "Fixture A", "A1", "Pack", 12),
            ("DemoGold", "Fixture B", "B1", "Pack", 0),
            ("DemoMint", "Fixture C", "C1", "Pack", 5),
            ("DemoRose", "Fixture D", "D1", "Pack", 18),
        ]
        cursor.executemany(
            """
            INSERT INTO medicines (brand_name, generic_name, strength, form, stock_available)
            VALUES (?, ?, ?, ?, ?)
            """,
            sample_medicines,
        )

    conn.commit()
    conn.close()


def get_all_medicines() -> list[dict[str, Any]]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM medicines ORDER BY brand_name ASC"
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def search_medicines(query: str) -> list[dict[str, Any]]:
    conn = get_connection()
    like_term = f"%{query.strip()}%"
    rows = conn.execute(
        """
        SELECT * FROM medicines
        WHERE brand_name LIKE ? OR generic_name LIKE ?
        ORDER BY stock_available DESC, brand_name ASC
        """,
        (like_term, like_term),
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_all_prescriptions() -> list[dict[str, Any]]:
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT 
            p.prescription_id,
            p.patient_name,
            m.brand_name,
            m.generic_name,
            m.strength,
            p.dosage,
            p.quantity,
            p.start_date,
            p.status,
            p.created_at
        FROM prescriptions p
        JOIN medicines m ON p.medicine_id = m.medicine_id
        ORDER BY p.prescription_id DESC
        """
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def create_prescription(
    token: str,
    patient_name: str,
    medicine_id: int,
    dosage: str,
    quantity: int,
    start_date: str,
) -> dict[str, Any]:
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("BEGIN IMMEDIATE")
        if cursor.execute("select 1 from prescriptions where token=?", (token,)).fetchone():
            raise ValueError("This draft has already been recorded.")
        # Deterministic stock check inside a transaction
        med = cursor.execute(
            "SELECT * FROM medicines WHERE medicine_id = ?", (medicine_id,)
        ).fetchone()

        if not med:
            raise ValueError(f"Medicine ID {medicine_id} does not exist in inventory.")

        if med["stock_available"] < quantity:
            raise ValueError(
                f"Insufficient stock for {med['brand_name']} ({med['strength']}). "
                f"Requested: {quantity}, Available: {med['stock_available']}."
            )

        # Deduct stock
        cursor.execute(
            """
            UPDATE medicines
            SET stock_available = stock_available - ?
            WHERE medicine_id = ?
            """,
            (quantity, medicine_id),
        )

        # Insert prescription
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute(
            """
            INSERT INTO prescriptions (token, patient_name, medicine_id, dosage, quantity, start_date, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 'SIMULATED', ?)
            """,
            (token, patient_name.strip(), medicine_id, dosage.strip(), quantity, start_date.strip(), created_at),
        )
        prescription_id = cursor.lastrowid
        conn.commit()

        return {
            "prescription_id": prescription_id,
            "patient_name": patient_name,
            "medicine": f"{med['brand_name']} ({med['generic_name']}) {med['strength']}",
            "quantity": quantity,
            "start_date": start_date,
            "status": "SIMULATED",
        }
    except Exception as exc:
        conn.rollback()
        raise exc
    finally:
        conn.close()