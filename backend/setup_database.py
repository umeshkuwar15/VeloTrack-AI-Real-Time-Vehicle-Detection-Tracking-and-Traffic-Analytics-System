"""Create the vehicle_analytics database and crossing_events table."""

import sys

import psycopg2
from psycopg2 import sql
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

from config import (
    POSTGRES_DB,
    POSTGRES_HOST,
    POSTGRES_PASSWORD,
    POSTGRES_PORT,
    POSTGRES_USER,
)
from db import SCHEMA_SQL, init_schema


def main():
    admin = psycopg2.connect(
        host=POSTGRES_HOST,
        port=POSTGRES_PORT,
        dbname="postgres",
        user=POSTGRES_USER,
        password=POSTGRES_PASSWORD,
    )
    admin.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    try:
        with admin.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (POSTGRES_DB,))
            if not cur.fetchone():
                cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(POSTGRES_DB)))
                print(f"Created database {POSTGRES_DB}")
            else:
                print(f"Database {POSTGRES_DB} already exists")
    finally:
        admin.close()

    init_schema()
    print("crossing_events table is ready")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"PostgreSQL setup failed: {exc}", file=sys.stderr)
        print("Set POSTGRES_PASSWORD in the project .env file and retry.", file=sys.stderr)
        sys.exit(1)
