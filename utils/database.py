import os
import psycopg
from psycopg.rows import dict_row
from contextlib import contextmanager
from dotenv import load_dotenv


# =====================================
# Load Environment Variables
# =====================================

load_dotenv(override=True)


# =====================================
# PostgreSQL Configuration
# =====================================

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://lionex@localhost:5432/lionex"
)


# =====================================
# Database Connection
# =====================================

def db():
    """
    Create a new PostgreSQL connection.
    """

    conn = psycopg.connect(
        DATABASE_URL,
        row_factory=dict_row
    )

    return conn


# =====================================
# Close Database
# =====================================

def close_db(conn):
    """
    Safely close a database connection.
    """

    if conn is not None:
        conn.close()


# =====================================
# Database Context Manager
# =====================================

@contextmanager
def get_db():
    """
    Context manager for automatic cleanup.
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
