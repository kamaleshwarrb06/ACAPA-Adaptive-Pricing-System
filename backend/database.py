"""
Database utility module for ACAPA FastAPI backend.
Connects to PostgreSQL using environment variables or existing defaults.
"""

import os
from contextlib import contextmanager
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

# Load environment variables from .env if present
current_dir = os.path.dirname(os.path.abspath(__file__))
project_dir = os.path.dirname(current_dir)
load_dotenv(os.path.join(current_dir, ".env"))
load_dotenv(os.path.join(project_dir, ".env"))

DB_HOST = os.getenv("ACAPA_DB_HOST") or os.getenv("DB_HOST", "localhost")
DB_NAME = os.getenv("ACAPA_DB_NAME") or os.getenv("DB_NAME", "ACAPA_DB")
DB_USER = os.getenv("ACAPA_DB_USER") or os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("ACAPA_DB_PASSWORD") or os.getenv("DB_PASSWORD")
DB_PORT = os.getenv("ACAPA_DB_PORT") or os.getenv("DB_PORT", "5432")

if not DB_PASSWORD:
    raise RuntimeError(
        "Database configuration error: Database password is not set. "
        "Please provide ACAPA_DB_PASSWORD in your environment or .env file."
    )

DB_CONFIG = {
    "host": DB_HOST,
    "database": DB_NAME,
    "user": DB_USER,
    "password": DB_PASSWORD,
    "port": DB_PORT
}


def get_db_connection():
    """
    Creates and returns a new PostgreSQL database connection.
    """
    return psycopg2.connect(**DB_CONFIG)


@contextmanager
def get_db_cursor(commit: bool = False):
    """
    Context manager providing a dictionary cursor.
    Automatically closes cursor and connection.
    """
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        yield cursor
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()
