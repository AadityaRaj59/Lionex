from flask import Blueprint, render_template, session, redirect, url_for, request

from utils.database import db


dashboard_bp = Blueprint("dashboard", __name__)


# ================= COMMENTS =================
def get_comments(post_id):
    conn = db()

    try:
        comments = conn.execute(
            """
            SELECT *
            FROM comments
            WHERE post_id = %s
            ORDER BY created_at DESC
            """,
            (post_id,)
        ).fetchall()

        return comments

    finally:
        conn.close()


# ================= DASHBOARD =================
@dashboard_bp.route("/dashboard")
def dashboard():

    if "user" not in session:
        return redirect(url_for("auth.login"))

    # ADD ID TO POSTS (IMPORTANT)
    feed = [
        {
            "id": 1,
            "author": "Dev Arya",
            "handle": "@devarya",
            "time": "2h ago",
            "content": "Just solved today's Lionex challenge using dynamic programming!",
            "image": None,
            "likes": 24
        },
        {
            "id": 2,
            "author": "Algo King",
            "handle": "@algoking",
            "time": "5h ago",
            "content": "Built a Flask AI assistant today.",
            "image": None,
            "likes": 11
        }
    ]

    # ATTACH COMMENTS TO EACH POST
    for post in feed:
        post["comments"] = get_comments(post["id"])

    stories = [
        {"name": "devarya"},
        {"name": "algoking"},
        {"name": "cyberninja"},
        {"name": "codehunter"},
        {"name": "neuraldev"},
        {"name": "quantcoder"},
        {"name": "flaskmaster"},
        {"name": "datasage"},
        {"name": "bitlord"},
        {"name": "zeroday"}
    ]

    return render_template(
        "dashboard.html",
        user=session["user"],
        feed=feed,
        stories=stories
    )


# ================= ADD COMMENT =================
@dashboard_bp.route("/add-comment/<int:post_id>", methods=["POST"])
def add_comment(post_id):

    if "user" not in session:
        return redirect(url_for("auth.login"))

    content = request.form.get("comment", "").strip()

    if not content:
        return redirect(url_for("dashboard.dashboard"))

    conn = db()

    try:
        conn.execute(
            """
            INSERT INTO comments (post_id, username, content)
            VALUES (%s, %s, %s)
            """,
            (post_id, session["user"], content)
        )

        conn.commit()

    finally:
        conn.close()

    return redirect(url_for("dashboard.dashboard"))


# ================= USER SEARCH =================
@dashboard_bp.route("/search-user", methods=["POST"])
def search_user():

    if "user" not in session:
        return redirect(url_for("auth.login"))

    username = request.form.get("username", "").strip()

    if not username:
        return render_template(
            "search_result.html",
            search="",
            user_found=None
        )

    conn = db()

    try:
        # Case-insensitive username search
        user = conn.execute(
            """
            SELECT *
            FROM users
            WHERE LOWER(username) = LOWER(%s)
            LIMIT 1
            """,
            (username,)
        ).fetchone()

    finally:
        conn.close()

    return render_template(
        "search_result.html",
        search=username,
        user_found=user
    )
