from pathlib import Path

import psycopg2
from psycopg2.extras import RealDictCursor

from config import (
    POSTGRES_DB,
    POSTGRES_HOST,
    POSTGRES_PASSWORD,
    POSTGRES_PORT,
    POSTGRES_USER,
)

SCHEMA_SQL = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")


def get_connection():
    return psycopg2.connect(
        host=POSTGRES_HOST,
        port=POSTGRES_PORT,
        dbname=POSTGRES_DB,
        user=POSTGRES_USER,
        password=POSTGRES_PASSWORD,
    )


def init_schema():
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(SCHEMA_SQL)
    finally:
        conn.close()


def insert_crossing(vehicle_id, vehicle_type, color, direction, source_type):
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO crossing_events
                        (vehicle_id, vehicle_type, color, direction, source_type)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (vehicle_id, vehicle_type, color, direction, source_type),
                )
    finally:
        conn.close()


def fetch_summary():
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT COUNT(*) AS total FROM crossing_events")
            total = cur.fetchone()["total"]

            cur.execute(
                """
                SELECT direction, COUNT(*) AS count
                FROM crossing_events
                GROUP BY direction
                """
            )
            direction_rows = {row["direction"]: row["count"] for row in cur.fetchall()}

            cur.execute(
                """
                SELECT vehicle_type, COUNT(*) AS count
                FROM crossing_events
                GROUP BY vehicle_type
                ORDER BY count DESC
                """
            )
            by_type = {row["vehicle_type"]: row["count"] for row in cur.fetchall()}

            cur.execute(
                """
                SELECT color, COUNT(*) AS count
                FROM crossing_events
                GROUP BY color
                ORDER BY count DESC
                """
            )
            by_color = {row["color"]: row["count"] for row in cur.fetchall()}

            cur.execute(
                """
                SELECT id, vehicle_id, vehicle_type, color, timestamp, direction, source_type
                FROM crossing_events
                ORDER BY timestamp DESC
                LIMIT 50
                """
            )
            recent = cur.fetchall()
            for row in recent:
                if row.get("timestamp"):
                    row["timestamp"] = row["timestamp"].isoformat()
    finally:
        conn.close()

    return {
        "total": total,
        "in_count": direction_rows.get("IN", 0),
        "out_count": direction_rows.get("OUT", 0),
        "by_type": by_type,
        "by_color": by_color,
        "recent": recent,
    }
