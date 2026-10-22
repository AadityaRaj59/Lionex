from datetime import datetime, timezone
from collections import Counter
import re

from flask import (
    Blueprint, jsonify, redirect, render_template,
    request, session, url_for
)

from utils.database import db

pulse_bp = Blueprint("pulse", __name__)


def _asset_url(value):
    """Normalize legacy upload paths without changing stored database values."""
    if not value:
        return None

    value = str(value).strip().replace("\\", "/")

    if value.startswith(("https://", "http://", "data:", "blob:")):
        return value

    value = value.lstrip("/")

    if value.startswith("static/"):
        value = value[len("static/"):]

    if value.startswith("uploads/"):
        return "/static/" + value

    return "/static/uploads/" + value


def _timestamp(value):
    if value is None:
        return 0.0

    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return 0.0

    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)

    return value.timestamp()


def _load_posts(conn, current_user, mode):
    following = mode == "following"

    if following:
        followed_liker = """
            (
                SELECT MIN(l.username)
                FROM likes l
                JOIN user_follows f
                  ON f.followed_username = l.username
                WHERE f.follower_username = %s
                  AND l.post_id = p.id
            ) AS followed_liker
        """
    else:
        followed_liker = "NULL::text AS followed_liker"

    media_filter = ""
    if mode in {"explore", "trending"}:
        media_filter = """
            AND (
                NULLIF(p.image, '') IS NOT NULL
                OR NULLIF(p.video, '') IS NOT NULL
                OR NULLIF(p.thumbnail, '') IS NOT NULL
                OR pi.image_path IS NOT NULL
            )
        """

    following_filter = ""
    if following:
        following_filter = """
            AND EXISTS (
                SELECT 1
                FROM likes l
                JOIN user_follows f
                  ON f.followed_username = l.username
                WHERE l.post_id = p.id
                  AND f.follower_username = %s
            )
        """

    if mode == "trending":
        ordering = """
            ORDER BY recent_views DESC,
                     like_count DESC,
                     lifetime_views DESC,
                     p.created_at DESC NULLS LAST
        """
    else:
        ordering = "ORDER BY p.created_at DESC NULLS LAST, p.id DESC"

    params = []
    if following:
        params.append(current_user)

    params.append(datetime.now().isoformat())

    if following:
        params.append(current_user)

    params.append(60)

    query = f"""
        SELECT
            p.*,
            u.name AS creator_name,
            u.username AS creator_username,
            u.profile_pic AS creator_profile_pic,
            pi.image_path AS gallery_image,
            {followed_liker},
            COALESCE(p.views, 0) AS lifetime_views,
            (
                SELECT COUNT(*)
                FROM likes l
                WHERE l.post_id = p.id
            ) AS like_count,
            (
                SELECT COUNT(*)
                FROM post_view_events pv
                WHERE pv.post_id = p.id
                  AND pv.created_at >= NOW() - INTERVAL '24 hours'
            ) AS recent_views
        FROM posts p
        LEFT JOIN users u
          ON u.username = p.username
        LEFT JOIN LATERAL (
            SELECT image_path
            FROM post_images
            WHERE post_id = p.id
            ORDER BY id
            LIMIT 1
        ) pi ON TRUE
        WHERE (
            p.expires_at IS NULL
            OR p.expires_at > %s
        )
          AND COALESCE(u.hidden, 0) = 0
          AND COALESCE(u.banned, 0) = 0
          AND COALESCE(u.deleted, 0) = 0
          {media_filter}
          {following_filter}
        {ordering}
        LIMIT %s
    """

    return conn.execute(query, params).fetchall()


def _load_reels(conn, current_user, mode):
    following = mode == "following"

    if following:
        followed_liker = """
            (
                SELECT MIN(liker.username)
                FROM reel_likes rl
                JOIN users liker
                  ON liker.id = rl.user_id
                JOIN user_follows f
                  ON f.followed_username = liker.username
                WHERE f.follower_username = %s
                  AND rl.reel_id = r.id
            ) AS followed_liker
        """
        following_filter = """
            AND EXISTS (
                SELECT 1
                FROM reel_likes rl
                JOIN users liker
                  ON liker.id = rl.user_id
                JOIN user_follows f
                  ON f.followed_username = liker.username
                WHERE rl.reel_id = r.id
                  AND f.follower_username = %s
            )
        """
    else:
        followed_liker = "NULL::text AS followed_liker"
        following_filter = ""

    if mode == "trending":
        ordering = """
            ORDER BY recent_views DESC,
                     recent_likes DESC,
                     total_views DESC,
                     like_count DESC,
                     r.created_at DESC NULLS LAST
        """
    else:
        ordering = "ORDER BY r.created_at DESC NULLS LAST, r.id DESC"

    params = []
    if following:
        params.append(current_user)
        params.append(current_user)

    params.append(60)

    query = f"""
        SELECT
            r.*,
            u.username AS creator_username,
            u.name AS creator_name,
            u.profile_pic AS creator_profile_pic,
            {followed_liker},
            (
                SELECT COUNT(*)
                FROM reel_likes rl
                WHERE rl.reel_id = r.id
            ) AS like_count,
            (
                SELECT COUNT(*)
                FROM reel_views rv
                WHERE rv.reel_id = r.id
            ) AS total_views,
            (
                SELECT COUNT(*)
                FROM reel_views rv
                WHERE rv.reel_id = r.id
                  AND rv.created_at >=
                      (CURRENT_TIMESTAMP - INTERVAL '24 hours')::timestamp
            ) AS recent_views,
            (
                SELECT COUNT(*)
                FROM reel_likes rl
                WHERE rl.reel_id = r.id
                  AND rl.created_at >= NOW() - INTERVAL '24 hours'
            ) AS recent_likes
        FROM reels r
        JOIN users u
          ON u.id = r.user_id
        WHERE r.visibility = 'public'
          AND r.deleted IS NOT TRUE
          AND COALESCE(u.hidden, 0) = 0
          AND COALESCE(u.banned, 0) = 0
          AND COALESCE(u.deleted, 0) = 0
          {following_filter}
        {ordering}
        LIMIT %s
    """

    return conn.execute(query, params).fetchall()


def _post_item(row):
    row = dict(row)

    is_video = bool(row.get("video")) or row.get("media_type") == "video"

    image_path = (
        row.get("thumbnail")
        if is_video
        else row.get("image") or row.get("gallery_image")
    )

    return {
        "kind": "post",
        "id": row["id"],
        "creator_username": row.get("creator_username") or "",
        "creator_name": row.get("creator_name") or row.get("author") or "Creator",
        "creator_profile_pic": row.get("creator_profile_pic"),
        "content": row.get("content") or "",
        "created_at": row.get("created_at"),
        "created_epoch": _timestamp(row.get("created_at")),
        "is_video": is_video,
        "preview_url": _asset_url(image_path),
        "media_url": _asset_url(row.get("video") if is_video else image_path),
        "url": url_for("view_post", post_id=row["id"]),
        "like_count": int(row.get("like_count") or 0),
        "total_views": int(row.get("lifetime_views") or 0),
        "recent_views": int(row.get("recent_views") or 0),
        "recent_likes": 0,
        "followed_liker": row.get("followed_liker"),
    }


def _reel_item(row):
    row = dict(row)

    return {
        "kind": "reel",
        "id": row["id"],
        "creator_username": row.get("creator_username") or "",
        "creator_name": row.get("creator_name") or "Creator",
        "creator_profile_pic": row.get("creator_profile_pic"),
        "content": row.get("caption") or "",
        "hashtags": row.get("hashtags") or "",
        "created_at": row.get("created_at"),
        "created_epoch": _timestamp(row.get("created_at")),
        "is_video": True,
        "preview_url": _asset_url(row.get("thumbnail_url")),
        "media_url": _asset_url(row.get("video_url")),
        "url": url_for("reels.reels"),
        "like_count": int(row.get("like_count") or 0),
        "total_views": int(row.get("total_views") or 0),
        "recent_views": int(row.get("recent_views") or 0),
        "recent_likes": int(row.get("recent_likes") or 0),
        "followed_liker": row.get("followed_liker"),
    }


@pulse_bp.route("/feed")
def explore():
    return _pulse_page("explore")


@pulse_bp.route("/following")
def following():
    return _pulse_page("following")


@pulse_bp.route("/trending")
def trending():
    return _pulse_page("trending")


def _pulse_page(mode):
    if "user" not in session:
        return redirect(url_for("login"))

    current_user = session["user"]
    conn = db()

    try:
        followed_rows = conn.execute(
            """
            SELECT followed_username
            FROM user_follows
            WHERE follower_username = %s
            """,
            (current_user,),
        ).fetchall()

        followed = {
            row["followed_username"]
            for row in followed_rows
        }

        posts = _load_posts(conn, current_user, mode)
        reels = _load_reels(conn, current_user, mode)
        creator_rows = conn.execute("""
            SELECT u.username, COALESCE(NULLIF(u.name, ''), u.username) AS name,
                   u.profile_pic
            FROM users u
            WHERE u.username <> %s
              AND COALESCE(u.hidden, 0) = 0
              AND COALESCE(u.banned, 0) = 0
              AND COALESCE(u.deleted, 0) = 0
              AND NOT EXISTS (
                  SELECT 1 FROM user_follows f
                  WHERE f.follower_username = %s
                    AND f.followed_username = u.username
              )
              AND (
                  EXISTS (
                      SELECT 1 FROM posts p
                      WHERE p.username = u.username
                        AND (NULLIF(p.image, '') IS NOT NULL
                             OR NULLIF(p.video, '') IS NOT NULL
                             OR NULLIF(p.thumbnail, '') IS NOT NULL)
                        AND (p.expires_at IS NULL OR p.expires_at > %s)
                  )
                  OR EXISTS (
                      SELECT 1 FROM reels r
                      WHERE r.user_id = u.id
                        AND r.visibility = 'public'
                        AND r.deleted IS NOT TRUE
                  )
              )
            ORDER BY
              (SELECT COUNT(*) FROM posts p
               WHERE p.username = u.username
                 AND p.created_at >= NOW() - INTERVAL '30 days') DESC,
              (SELECT COUNT(*) FROM reels r
               WHERE r.user_id = u.id AND r.deleted IS NOT TRUE
                 AND r.visibility = 'public') DESC,
              u.username
            LIMIT 8
        """, (current_user, current_user, datetime.now().isoformat())).fetchall()
    finally:
        conn.close()

    items = [_post_item(row) for row in posts]
    items.extend(_reel_item(row) for row in reels)

    if mode == "trending":
        items.sort(
            key=lambda item: (
                item["recent_views"],
                item["recent_likes"],
                item["total_views"],
                item["like_count"],
                item["created_epoch"],
            ),
            reverse=True,
        )
    else:
        items.sort(
            key=lambda item: item["created_epoch"],
            reverse=True,
        )

    items = items[:72]


    topic_counts = Counter()
    for item in items:
        topic_source = f"{item.get('content', '')} {item.get('hashtags', '')}"
        tags = {tag.lower() for tag in re.findall(r"(?<!\w)#([A-Za-z0-9_]+)", topic_source)}
        for tag in tags:
            topic_counts[tag] += 1
    popular_topics = [
        {"tag": tag, "count": count}
        for tag, count in topic_counts.most_common(5)
    ]

    creator_suggestions = []
    suggestion_seen = set()
    for creator in creator_rows:
        username = creator["username"]
        if username in suggestion_seen:
            continue
        suggestion_seen.add(username)
        creator_suggestions.append({
            "username": username,
            "name": creator["name"],
            "profile_pic": creator["profile_pic"],
            "is_following": username in followed,
        })

    for item in items:
        item["is_following"] = item["creator_username"] in followed
        created_at = item["created_at"]
        if hasattr(created_at, "strftime"):
            item["created_label"] = created_at.strftime("%b %d")
        else:
            item["created_label"] = ""

    titles = {
        "explore": ("Pulse", "Discover what is happening across Lionex."),
        "following": (
            "Following",
            "Posts and Reels liked by creators you follow.",
        ),
        "trending": (
            "Trending",
            "Ranked by recorded views, recent momentum and real engagement.",
        ),
    }

    title, description = titles[mode]

    return render_template(
        "pulse.html",
        user=current_user,
        active_page="pulse",
        mode=mode,
        title=title,
        description=description,
        items=items,
        followed_count=len(followed),
        popular_topics=popular_topics,
        creator_suggestions=creator_suggestions,
    )


@pulse_bp.post("/api/follow/<username>")
def follow_user(username):
    if "user" not in session:
        return jsonify({"success": False, "error": "login_required"}), 401

    current_user = session["user"]
    if username == current_user:
        return jsonify({"success": False, "error": "cannot_follow_self"}), 400

    data = request.get_json(silent=True) or {}
    action = data.get("action")

    if action not in {"follow", "unfollow"}:
        return jsonify({"success": False, "error": "invalid_action"}), 400

    conn = db()

    try:
        target = conn.execute(
            """
            SELECT username
            FROM users
            WHERE username = %s
              AND COALESCE(hidden, 0) = 0
              AND COALESCE(banned, 0) = 0
              AND COALESCE(deleted, 0) = 0
            """,
            (username,),
        ).fetchone()

        if not target:
            return jsonify({"success": False, "error": "user_not_found"}), 404

        if action == "follow":
            conn.execute(
                """
                INSERT INTO user_follows
                    (follower_username, followed_username)
                VALUES (%s, %s)
                ON CONFLICT DO NOTHING
                """,
                (current_user, username),
            )
        else:
            conn.execute(
                """
                DELETE FROM user_follows
                WHERE follower_username = %s
                  AND followed_username = %s
                """,
                (current_user, username),
            )

        conn.commit()

        return jsonify({
            "success": True,
            "following": action == "follow",
            "username": username,
        })

    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
