from flask import (
    render_template,
    session,
    redirect
)

from root.auth import require_root
from services.encryption_service import decrypt_text


def register_user_routes(root_bp):

    # ================= USERS LIST =================

    @root_bp.route("/root/users")
    @require_root
    def root_users():

        from utils.database import db

        conn = db()

        users = conn.execute("""
            SELECT
                id,
                username,
                email,
                verified,
                role,
                hidden
            FROM users
            ORDER BY id DESC
        """).fetchall()

        conn.close()

        return render_template(
            "root/users.html",
            users=users
        )

    # ================= USER OVERVIEW =================

    @root_bp.route("/root/user/<username>")
    @require_root
    def root_user_view(username):

        from utils.database import db

        conn = db()

        user = conn.execute("""
            SELECT *
            FROM users
            WHERE username=%s
        """, (
            username,
        )).fetchone()

        if not user:

            conn.close()

            return "User not found", 404

        post_count = conn.execute("""
            SELECT COUNT(*) AS c
            FROM posts
            WHERE username=%s
        """, (
            username,
        )).fetchone()["c"]

        comment_count = conn.execute("""
            SELECT COUNT(*) AS c
            FROM comments
            WHERE username=%s
        """, (
            username,
        )).fetchone()["c"]

        message_count = conn.execute("""
            SELECT COUNT(*) AS c
            FROM messages
            WHERE sender=%s
               OR receiver=%s
        """, (
            username,
            username
        )).fetchone()["c"]

        connection_count = conn.execute("""
            SELECT COUNT(*) AS c
            FROM connections
            WHERE user1=%s
               OR user2=%s
        """, (
            username,
            username
        )).fetchone()["c"]

        conn.close()

        return render_template(
            "root/user_view.html",
            user=user,
            post_count=post_count,
            comment_count=comment_count,
            message_count=message_count,
            connection_count=connection_count
        )

    # ================= USER POSTS =================

    @root_bp.route("/root/user/<username>/posts")
    @require_root
    def root_user_posts(username):

        from utils.database import db

        conn = db()

        user = conn.execute("""
            SELECT *
            FROM users
            WHERE username=%s
        """, (
            username,
        )).fetchone()

        if not user:

            conn.close()

            return "User not found", 404

        posts = conn.execute("""
            SELECT *
            FROM posts
            WHERE username=%s
            ORDER BY id DESC
        """, (
            username,
        )).fetchall()

        conn.close()

        return render_template(
            "root/user_posts.html",
            user=user,
            posts=posts
        )

    # ================= USER COMMENTS =================

    @root_bp.route("/root/user/<username>/comments")
    @require_root
    def root_user_comments(username):

        from utils.database import db

        conn = db()

        user = conn.execute("""
            SELECT *
            FROM users
            WHERE username=%s
        """, (
            username,
        )).fetchone()

        if not user:

            conn.close()

            return "User not found", 404

        comments = conn.execute("""
            SELECT *
            FROM comments
            WHERE username=%s
            ORDER BY id DESC
        """, (
            username,
        )).fetchall()

        conn.close()

        return render_template(
            "root/user_comments.html",
            user=user,
            comments=comments
        )

    # ================= USER MESSAGES =================

    @root_bp.route("/root/user/<username>/messages")
    @require_root
    def root_user_messages(username):

        from utils.database import db

        conn = db()

        user = conn.execute("""
            SELECT *
            FROM users
            WHERE username=%s
        """, (
            username,
        )).fetchone()

        if not user:

            conn.close()

            return "User not found", 404

        messages = conn.execute("""
            SELECT *
            FROM messages
            WHERE sender=%s
               OR receiver=%s
            ORDER BY id DESC
        """, (
            username,
            username
        )).fetchall()

        decrypted_messages = []

        for msg in messages:

            msg = dict(msg)

            try:
                msg["content"] = (
                    decrypt_text(msg["content"])
                    if msg.get("content")
                    else ""
                )

            except Exception as e:

                print(
                    f"[ROOT USER MESSAGE DECRYPT ERROR] "
                    f"message_id={msg.get('id')}:",
                    e
                )

                msg["content"] = "[Unable to decrypt message]"

            decrypted_messages.append(msg)

        messages = decrypted_messages

        conn.close()

        return render_template(
            "root/user_messages.html",
            user=user,
            messages=messages
        )

    # ================= USER CONNECTIONS =================

    @root_bp.route("/root/user/<username>/connections")
    @require_root
    def root_user_connections(username):

        from utils.database import db

        conn = db()

        user = conn.execute("""
            SELECT *
            FROM users
            WHERE username=%s
        """, (
            username,
        )).fetchone()

        if not user:

            conn.close()

            return "User not found", 404

        connections = conn.execute("""
            SELECT *
            FROM connections
            WHERE user1=%s
               OR user2=%s
            ORDER BY id DESC
        """, (
            username,
            username
        )).fetchall()

        conn.close()

        return render_template(
            "root/user_connections.html",
            user=user,
            connections=connections
        )

    # ================= LOGIN AS USER =================

    @root_bp.route("/root/login-as/<username>")
    @require_root
    def root_login_as(username):

        from utils.database import db

        conn = db()

        user = conn.execute("""
            SELECT *
            FROM users
            WHERE username=%s
        """, (
            username,
        )).fetchone()

        conn.close()

        if not user:
            return "User not found", 404

        if "root_user" not in session:

            session["root_user"] = session["user"]

        session["user"] = user["username"]

        session["impersonation"] = True

        return redirect(
            f"/profile/{username}"
        )

    # ================= RETURN TO ROOT =================

    @root_bp.route("/root/return")
    def root_return():

        if "root_user" not in session:

            return redirect("/")

        session["user"] = session["root_user"]

        session.pop(
            "root_user",
            None
        )

        session.pop(
            "impersonation",
            None
        )

        return redirect("/root")
