from flask import Blueprint, render_template, request, redirect, url_for, session
from werkzeug.security import check_password_hash

from utils.database import db


auth_bp = Blueprint("auth", __name__)


# =====================================
# Login
# =====================================

@auth_bp.route("/", methods=["GET", "POST"])
def login():

    # If already logged in → dashboard
    if "user" in session:
        return redirect(url_for("dashboard.dashboard"))

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        conn = db()

        try:
            user = conn.execute(
                "SELECT * FROM users WHERE username = %s",
                (username,)
            ).fetchone()

        finally:
            conn.close()

        if user and check_password_hash(
            user["password"],
            password
        ):
            session["user"] = user["username"]

            return redirect(
                url_for("dashboard.dashboard")
            )

        return "Invalid credentials"

    return render_template("login.html")
