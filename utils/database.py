import os
import sqlite3
from contextlib import contextmanager


# =====================================================
# DATABASE CONFIG
# =====================================================

DB_PATH = os.getenv("DB_PATH", "users.db")


# =====================================================
# CONNECTION
# =====================================================

def db():
    """
    Create a new SQLite connection.
    """

    conn = sqlite3.connect(DB_PATH)

    conn.row_factory = sqlite3.Row

    # Enable foreign key constraints
    conn.execute("PRAGMA foreign_keys = ON;")

    return conn


# =====================================================
# CLOSE CONNECTION
# =====================================================

def close_db(conn):
    """
    Safely close a database connection.
    """

    if conn is not None:
        conn.close()


# =====================================================
# CONTEXT MANAGER
# =====================================================

@contextmanager
def db():
    conn = sqlite3.connect(
        DB_PATH,
        timeout=30,
        check_same_thread=False
    )

    conn.row_factory = sqlite3.Row

    conn.execute("PRAGMA foreign_keys = ON;")

    conn.execute("PRAGMA journal_mode=WAL;")

    conn.execute("PRAGMA synchronous=NORMAL;")

    return conn
