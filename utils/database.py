import os
import psycopg
from psycopg.rows import dict_row
from contextlib import contextmanager


DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://lionex@localhost:5432/lionex"
)


def db():
    """
    Create a new PostgreSQL connection.
    """

    conn = psycopg.connect(
        DATABASE_URL,
        row_factory=dict_row
    )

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
            conn.execute(
                "SELECT * FROM users WHERE username = %s",
                (username,)
            )
    """

    conn = db()

    try:
        yield conn
        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()
