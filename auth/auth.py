from flask import Blueprint, render_template, request, redirect, url_for, session
import sqlite3
from werkzeug.security import check_password_hash
from config.settings import DB_PATH

auth_bp = Blueprint("auth", __name__)

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@auth_bp.route("/", methods=["GET", "POST"])
def login():
    # If already logged in → dashboard
    if "user" in session:
        return redirect(url_for("dashboard.dashboard"))

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = db()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE username=?", (username,))
        user = cur.fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user"] = user["username"]
            return redirect(url_for("dashboard.dashboard"))

        return "Invalid credentials"

    return render_template("login.html")

