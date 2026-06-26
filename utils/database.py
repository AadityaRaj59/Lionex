import sqlite3
from flask import current_app, has_app_context

def db():
    print("HAS APP CONTEXT:", has_app_context())

    conn = sqlite3.connect(
        current_app.config["DB_PATH"]
    )

    conn.row_factory = sqlite3.Row
    return conn
