from flask import (
    render_template,
    redirect,
    url_for
)

from root.auth import require_root


def register_post_routes(root_bp):

    # ================= ALL POSTS =================

    @root_bp.route("/root/posts")
    @require_root
    def root_posts():

        from utils.database import db

        conn = db()

        posts = conn.execute("""
            SELECT *
            FROM posts
            ORDER BY id DESC
        """).fetchall()

        feed = []

        for post in posts:

            images = conn.execute("""
                SELECT image_path
                FROM post_images
                WHERE post_id=%s
            """, (
                post["id"],
            )).fetchall()

            image_list = [
                img["image_path"]
                for img in images
            ]

            comments_count = conn.execute("""
                SELECT COUNT(*) AS c
                FROM comments
                WHERE post_id=%s
            """, (
                post["id"],
            )).fetchone()["c"]

            likes_count = conn.execute("""
                SELECT COUNT(*) AS c
                FROM likes
                WHERE post_id=%s
            """, (
                post["id"],
            )).fetchone()["c"]

            feed.append({
                "post": post,
                "images": image_list,
                "comments_count": comments_count,
                "likes_count": likes_count
            })

        conn.close()

        return render_template(
            "root/posts.html",
            feed=feed
        )

    # ================= DELETE POST =================

    @root_bp.route("/root/post/<int:post_id>/delete")
    @require_root
    def root_delete_post(post_id):

        from utils.database import db

        conn = db()

        conn.execute("""
            DELETE FROM likes
            WHERE post_id=%s
        """, (
            post_id,
        ))

        conn.execute("""
            DELETE FROM comments
            WHERE post_id=%s
        """, (
            post_id,
        ))

        conn.execute("""
            DELETE FROM post_images
            WHERE post_id=%s
        """, (
            post_id,
        ))

        conn.execute("""
            DELETE FROM posts
            WHERE id=%s
        """, (
            post_id,
        ))

        conn.commit()
        conn.close()

        return redirect(
            url_for(
                "root.root_posts"
            )
        )

    # ================= PIN POST =================

    @root_bp.route("/root/post/<int:post_id>/pin")
    @require_root
    def root_pin_post(post_id):

        from utils.database import db

        conn = db()

        conn.execute("""
            UPDATE posts
            SET pinned=1
            WHERE id=%s
        """, (
            post_id,
        ))

        conn.commit()
        conn.close()

        return redirect(
            url_for(
                "root.root_posts"
            )
        )

    # ================= UNPIN POST =================

    @root_bp.route("/root/post/<int:post_id>/unpin")
    @require_root
    def root_unpin_post(post_id):

        from utils.database import db

        conn = db()

        conn.execute("""
            UPDATE posts
            SET pinned=0
            WHERE id=%s
        """, (
            post_id,
        ))

        conn.commit()
        conn.close()

        return redirect(
            url_for(
                "root.root_posts"
            )
        )
