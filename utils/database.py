import os
import sqlite3
from contextlib import contextmanager



DB_PATH = os.getenv("DB_PATH", "users.db")



def db():
    """
    Create a new SQLite connection.
    """

    conn = sqlite3.connect(
        DB_PATH,
        timeout=30,
        check_same_thread=False
    )

    conn.row_factory = sqlite3.Row

    # Enable foreign key constraints
    conn.execute("PRAGMA foreign_keys = ON;")

    # Better concurrency
    conn.execute("PRAGMA journal_mode=WAL;")

    # Better performance
    conn.execute("PRAGMA synchronous=NORMAL;")

    return conn



def close_db(conn):
    """
    Safely close a database connection.
    """

    if conn is not None:
        conn.close()



@contextmanager
def get_db():
    """
    Context manager for automatic cleanup.

    Example:
        with get_db() as conn:
            conn.execute(...)
    """

    conn = db()

    try:
        yield conn

    finally:
        conn.close()
