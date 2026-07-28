import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Optional

import psycopg2
from psycopg2.pool import SimpleConnectionPool
from dotenv import load_dotenv

load_dotenv()

_pool: Optional[SimpleConnectionPool] = None
_SQLITE_DB_PATH = Path(__file__).with_name("streak_tracker.db")
_backend_name = "sqlite"


def is_sqlite() -> bool:
    database_url = os.getenv("DATABASE_URL", "").strip()
    return not database_url or database_url.startswith("sqlite://")


def get_param_placeholder() -> str:
    return "?" if _backend_name == "sqlite" else "%s"


def get_pool() -> SimpleConnectionPool:
    global _pool
    if _pool is None:
        database_url = os.getenv("DATABASE_URL", "").strip()
        if not database_url or database_url.startswith("sqlite://"):
            raise RuntimeError("SQLite mode selected")
        try:
            _pool = SimpleConnectionPool(minconn=1, maxconn=5, dsn=database_url)
        except Exception:
            raise RuntimeError("Unable to connect to configured PostgreSQL database")
    return _pool


@contextmanager
def get_cursor(commit: bool = False):
    global _backend_name

    if is_sqlite():
        _backend_name = "sqlite"
        conn = sqlite3.connect(_SQLITE_DB_PATH)
        cur = conn.cursor()
        try:
            yield cur
            if commit:
                conn.commit()
        except Exception:
            if commit:
                conn.rollback()
            raise
        finally:
            cur.close()
            conn.close()
        return

    try:
        _backend_name = "postgres"
        pool = get_pool()
        conn = pool.getconn()
        try:
            with conn.cursor() as cur:
                yield cur
            if commit:
                conn.commit()
        except Exception:
            if commit:
                conn.rollback()
            raise
        finally:
            pool.putconn(conn)
    except RuntimeError:
        _backend_name = "sqlite"
        conn = sqlite3.connect(_SQLITE_DB_PATH)
        cur = conn.cursor()
        try:
            yield cur
            if commit:
                conn.commit()
        except Exception:
            if commit:
                conn.rollback()
            raise
        finally:
            cur.close()
            conn.close()


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS trackers (
    slug TEXT PRIMARY KEY,
    topic TEXT NOT NULL,
    created_at DATE NOT NULL DEFAULT CURRENT_DATE
);

CREATE TABLE IF NOT EXISTS entries (
    slug TEXT NOT NULL REFERENCES trackers(slug) ON DELETE CASCADE,
    log_date DATE NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (slug, log_date)
);

CREATE INDEX IF NOT EXISTS idx_entries_slug ON entries(slug);
"""


def init_db():
    """Create tables if they don't exist. Called on app startup."""
    with get_cursor(commit=True) as cur:
        statements = [statement.strip() for statement in SCHEMA_SQL.split(";") if statement.strip()]
        for statement in statements:
            cur.execute(statement)