from functools import wraps

from flask import (
    session,
    redirect,
    abort
)


def is_root():

    if "user" not in session:
        return False

    try:

        from utils.database import db

        conn = db()

        user = conn.execute("""
            SELECT role
            FROM users
            WHERE username=%s
        """, (
            session["user"],
        )).fetchone()

        conn.close()

        if not user:
            return False

        return user["role"] == "super_admin"

    except Exception:

        return False


def require_root(func):

    @wraps(func)
    def wrapper(*args, **kwargs):

        if "user" not in session:
            return redirect("/login")

        if not is_root():
            abort(403)

        return func(*args, **kwargs)

    return wrapper
