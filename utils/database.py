import os
import sqlite3

DB_PATH = os.getenv("DB_PATH", "users.db")

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def close_db(conn):
    if conn:
        conn.close()
