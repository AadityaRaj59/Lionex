from flask import (
    Blueprint,
    render_template
)

from root.auth import require_root

root_bp = Blueprint(
    "root",
    __name__
)


# ================= ROOT DASHBOARD =================

@root_bp.route("/root")
@require_root
def dashboard():

    from utils.database import db
    from ai.ai_profiles import AI_PROFILES

    conn = db()

    total_users = conn.execute("""
        SELECT COUNT(*) AS c
        FROM users
    """).fetchone()["c"]

    total_posts = conn.execute("""
        SELECT COUNT(*) AS c
        FROM posts
    """).fetchone()["c"]

    total_comments = conn.execute("""
        SELECT COUNT(*) AS c
        FROM comments
    """).fetchone()["c"]

    total_messages = conn.execute("""
        SELECT COUNT(*) AS c
        FROM messages
    """).fetchone()["c"]

    total_connections = conn.execute("""
        SELECT COUNT(*) AS c
        FROM connections
    """).fetchone()["c"]

    conn.close()

    return render_template(
        "root/dashboard.html",
        total_users=total_users,
        total_posts=total_posts,
        total_comments=total_comments,
        total_messages=total_messages,
        total_connections=total_connections,
        total_ai=len(AI_PROFILES)
    )


# ================= MODULE REGISTRATION =================

from root.users import register_user_routes
from root.moderation import register_moderation_routes
from root.payments import register_payment_routes


register_user_routes(
    root_bp
)

register_moderation_routes(
    root_bp
)

register_payment_routes(
    root_bp
)
