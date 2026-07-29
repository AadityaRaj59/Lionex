import sqlite3
from contextlib import closing
from datetime import datetime


class ReelService:

    def __init__(self, database_path):
        self.database_path = database_path

    # =====================================================
    # DATABASE
    # =====================================================

    def get_connection(self):
        conn = sqlite3.connect(self.database_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    # =====================================================
    # HELPERS
    # =====================================================

    def execute(self, query, params=()):

        with closing(self.get_connection()) as conn:

            cursor = conn.cursor()

            cursor.execute(query, params)

            conn.commit()

            return cursor

    def fetchone(self, query, params=()):

        with closing(self.get_connection()) as conn:

            cursor = conn.cursor()

            cursor.execute(query, params)

            row = cursor.fetchone()

            return dict(row) if row else None

    def fetchall(self, query, params=()):

        with closing(self.get_connection()) as conn:

            cursor = conn.cursor()

            cursor.execute(query, params)

            rows = cursor.fetchall()

            return [dict(row) for row in rows]
            
     def get_user_id(self, username):

        row = self.fetchone(
            """
            SELECT id
            FROM users
            WHERE username=?
            """,
            (username,)
        )

        return row["id"] if row else None

    # =====================================================
    # REELS
    # =====================================================

    def get_reels(self, limit=20, offset=0):

        reels = self.fetchall(
            """

            SELECT

                r.*,

                u.username,
                u.name,
                u.profile_pic

            FROM reels r

            JOIN users u

                ON r.user_id = u.id

            WHERE

                r.deleted = 0

                AND r.visibility = 'public'

            ORDER BY

                r.created_at DESC

            LIMIT ?

            OFFSET ?

            """,

            (limit, offset),

        )

        for reel in reels:

            reel["like_count"] = self.get_like_count(
                reel["id"]
            )

            reel["comment_count"] = self.get_comment_count(
                reel["id"]
            )

            reel["share_count"] = self.get_share_count(
                reel["id"]
            )

            reel["repost_count"] = self.get_repost_count(
                reel["id"]
            )

            reel["save_count"] = self.get_save_count(
                reel["id"]
            )

            reel["view_count"] = self.get_view_count(
                reel["id"]
            )

        return reels
    # =====================================================
    # SINGLE REEL
    # =====================================================

    def get_reel(self, reel_id):

        reel = self.fetchone(

            """
            SELECT *
            FROM reels
            WHERE id=?
            """,

            (reel_id,),
        )

        if not reel:

            return None

        reel["like_count"] = self.get_like_count(reel_id)

        reel["comment_count"] = self.get_comment_count(reel_id)

        reel["share_count"] = self.get_share_count(reel_id)

        reel["repost_count"] = self.get_repost_count(reel_id)

        reel["save_count"] = self.get_save_count(reel_id)

        reel["view_count"] = self.get_view_count(reel_id)

        return reel

    # =====================================================
    # VIEWS
    # =====================================================

    def add_view(self, reel_id, user_id):

        self.execute(

            """
            INSERT INTO reel_views
            (
                reel_id,
                user_id,
                watch_time,
                completed,
                created_at
            )
            VALUES
            (?, ?, ?, ?, ?)
            """,

            (

                reel_id,

                user_id,

                0,

                0,

                datetime.utcnow(),

            ),

        )

    def update_watch_time(

        self,

        reel_id,

        user_id,

        seconds,

        completed=False,

    ):

        self.execute(

            """
            UPDATE reel_views

            SET

                watch_time=?,

                completed=?

            WHERE

                reel_id=?

            AND

                user_id=?
            """,

            (

                seconds,

                int(completed),

                reel_id,

                user_id,

            ),

        )

    # =====================================================
    # COUNTS
    # =====================================================

    def get_like_count(self, reel_id):

        row = self.fetchone(

            """
            SELECT COUNT(*) AS total
            FROM reel_likes
            WHERE reel_id=?
            """,

            (reel_id,),
        )

        return row["total"]

    def get_comment_count(self, reel_id):

        row = self.fetchone(

            """
            SELECT COUNT(*) AS total
            FROM reel_comments
            WHERE reel_id=?
            """,

            (reel_id,),
        )

        return row["total"]

    def get_share_count(self, reel_id):

        row = self.fetchone(

            """
            SELECT COUNT(*) AS total
            FROM reel_shares
            WHERE reel_id=?
            """,

            (reel_id,),
        )

        return row["total"]

    def get_repost_count(self, reel_id):

        row = self.fetchone(

            """
            SELECT COUNT(*) AS total
            FROM reel_reposts
            WHERE reel_id=?
            """,

            (reel_id,),
        )

        return row["total"]

    def get_save_count(self, reel_id):

        row = self.fetchone(

            """
            SELECT COUNT(*) AS total
            FROM reel_saves
            WHERE reel_id=?
            """,

            (reel_id,),
        )

        return row["total"]

    def get_view_count(self, reel_id):

        row = self.fetchone(

            """
            SELECT COUNT(*) AS total
            FROM reel_views
            WHERE reel_id=?
            """,

            (reel_id,),
        )

        return row["total"]
        

    # LIKES
    def has_liked(self, reel_id, user_id):

        row = self.fetchone(
            """
            SELECT id
            FROM reel_likes
            WHERE reel_id = ?
            AND user_id = ?
            """,
            (reel_id, user_id),
        )

        return row is not None


    def like_reel(self, reel_id, user_id):

        if self.has_liked(reel_id, user_id):

            return {
                "success": False,
                "message": "Already liked.",
                "likes": self.get_like_count(reel_id),
            }

        self.execute(
            """
            INSERT INTO reel_likes
            (
                reel_id,
                user_id,
                created_at
            )
            VALUES
            (?, ?, ?)
            """,
            (
                reel_id,
                user_id,
                datetime.utcnow(),
            ),
        )

        return {
            "success": True,
            "liked": True,
            "likes": self.get_like_count(reel_id),
        }


    def unlike_reel(self, reel_id, user_id):

        self.execute(
            """
            DELETE FROM reel_likes
            WHERE reel_id = ?
            AND user_id = ?
            """,
            (
                reel_id,
                user_id,
            ),
        )

        return {
            "success": True,
            "liked": False,
            "likes": self.get_like_count(reel_id),
        }


    # SAVES


    def has_saved(self, reel_id, user_id):

        row = self.fetchone(
            """
            SELECT id
            FROM reel_saves
            WHERE reel_id = ?
            AND user_id = ?
            """,
            (reel_id, user_id),
        )

        return row is not None


    def save_reel(self, reel_id, user_id):

        if self.has_saved(reel_id, user_id):

            return {
                "success": False,
                "message": "Already saved."
            }

        self.execute(
            """
            INSERT INTO reel_saves
            (
                reel_id,
                user_id,
                created_at
            )
            VALUES
            (?, ?, ?)
            """,
            (
                reel_id,
                user_id,
                datetime.utcnow(),
            ),
        )

        return {
            "success": True,
            "saved": True,
            "count": self.get_save_count(reel_id),
        }


    def unsave_reel(self, reel_id, user_id):

        self.execute(
            """
            DELETE
            FROM reel_saves
            WHERE reel_id = ?
            AND user_id = ?
            """,
            (
                reel_id,
                user_id,
            ),
        )

        return {
            "success": True,
            "saved": False,
            "count": self.get_save_count(reel_id),
        }



    # REPOSTS

    def has_reposted(self, reel_id, user_id):

        row = self.fetchone(
            """
            SELECT id
            FROM reel_reposts
            WHERE reel_id = ?
            AND user_id = ?
            """,
            (
                reel_id,
                user_id,
            ),
        )

        return row is not None


    def repost_reel(self, reel_id, user_id):

        if self.has_reposted(reel_id, user_id):

            return {
                "success": False,
                "message": "Already reposted."
            }

        self.execute(
            """
            INSERT INTO reel_reposts
            (
                reel_id,
                user_id,
                created_at
            )
            VALUES
            (?, ?, ?)
            """,
            (
                reel_id,
                user_id,
                datetime.utcnow(),
            ),
        )

        return {
            "success": True,
            "reposted": True,
            "count": self.get_repost_count(reel_id),
        }


    def undo_repost(self, reel_id, user_id):

        self.execute(
            """
            DELETE
            FROM reel_reposts
            WHERE reel_id = ?
            AND user_id = ?
            """,
            (
                reel_id,
                user_id,
            ),
        )

        return {
            "success": True,
            "reposted": False,
            "count": self.get_repost_count(reel_id),
        }
        
        # =====================================================
    # COMMENTS
    # =====================================================

    def add_comment(self, reel_id, user_id, comment, parent_comment=None):

        comment = comment.strip()

        if not comment:
            return {
                "success": False,
                "message": "Comment cannot be empty."
            }

        self.execute(
            """
            INSERT INTO reel_comments
            (
                reel_id,
                user_id,
                parent_comment,
                comment,
                created_at
            )
            VALUES
            (?, ?, ?, ?, ?)
            """,
            (
                reel_id,
                user_id,
                parent_comment,
                comment,
                datetime.utcnow(),
            ),
        )

        return {
            "success": True,
            "comments": self.get_comment_count(reel_id),
        }



    # GET COMMENTS

    def get_comments(self, reel_id):

        return self.fetchall(
            """
            SELECT
                rc.*,
                u.username,
                u.profile_picture
            FROM reel_comments rc
            JOIN users u
                ON rc.user_id = u.id
            WHERE rc.reel_id = ?
            ORDER BY rc.created_at DESC
            """,
            (reel_id,),
        )



    # SINGLE COMMENT


    def get_comment(self, comment_id):

        return self.fetchone(
            """
            SELECT *
            FROM reel_comments
            WHERE id = ?
            """,
            (comment_id,),
        )


    # EDIT COMMENT

    def edit_comment(self, comment_id, user_id, new_text):

        comment = self.get_comment(comment_id)

        if not comment:

            return {
                "success": False,
                "message": "Comment not found."
            }

        if comment["user_id"] != user_id:

            return {
                "success": False,
                "message": "Permission denied."
            }

        self.execute(
            """
            UPDATE reel_comments
            SET comment = ?
            WHERE id = ?
            """,
            (
                new_text.strip(),
                comment_id,
            ),
        )

        return {
            "success": True
        }


    # =====================================================
    # DELETE COMMENT
    # =====================================================

    def delete_comment(self, comment_id, user_id):

        comment = self.get_comment(comment_id)

        if not comment:

            return {
                "success": False
            }

        if comment["user_id"] != user_id:

            return {
                "success": False
            }

        self.execute(
            """
            DELETE
            FROM reel_comments
            WHERE id = ?
            """,
            (comment_id,),
        )

        return {
            "success": True
        }


    # =====================================================
    # REPLIES
    # =====================================================

    def get_replies(self, parent_comment):

        return self.fetchall(
            """
            SELECT
                rc.*,
                u.username,
                u.profile_picture
            FROM reel_comments rc
            JOIN users u
                ON rc.user_id = u.id
            WHERE rc.parent_comment = ?
            ORDER BY rc.created_at ASC
            """,
            (parent_comment,),
        )
        
         # =====================================================
    # SHARES
    # =====================================================

    def share_reel(self, reel_id, user_id, shared_to="external"):

        """
        shared_to examples:

        external
        dm
        feed
        copy_link

        """

        self.execute(

            """
            INSERT INTO reel_shares
            (
                reel_id,
                user_id,
                shared_to,
                created_at
            )
            VALUES
            (?, ?, ?, ?)
            """,

            (

                reel_id,

                user_id,

                shared_to,

                datetime.utcnow(),

            ),

        )

        return {

            "success": True,

            "shares": self.get_share_count(reel_id)

        }


    # =====================================================
    # COPY LINK
    # =====================================================

    def copy_link(self, reel_id, user_id):

        """
        Copying a link is also treated
        as a share.
        """

        self.execute(

            """
            INSERT INTO reel_shares
            (
                reel_id,
                user_id,
                shared_to,
                created_at
            )
            VALUES
            (?, ?, ?, ?)
            """,

            (

                reel_id,

                user_id,

                "copy_link",

                datetime.utcnow(),

            ),

        )

        return {

            "success": True,

            "link": f"/reels/{reel_id}",

            "shares": self.get_share_count(reel_id)

        }


    # =====================================================
    # GET SHARES
    # =====================================================

    def get_shares(self, reel_id):

        return self.fetchall(

            """
            SELECT
                rs.*,
                u.username,
                u.profile_picture

            FROM reel_shares rs

            JOIN users u

            ON rs.user_id = u.id

            WHERE rs.reel_id = ?

            ORDER BY rs.created_at DESC

            """,

            (reel_id,),

        )
        
         # =====================================================
    # REPORT REEL
    # =====================================================

    def report_reel(self, reel_id, user_id, reason):

        reason = reason.strip()

        if not reason:

            return {
                "success": False,
                "message": "Reason is required."
            }

        self.execute(
            """
            INSERT INTO reel_reports
            (
                reel_id,
                user_id,
                reason,
                created_at
            )
            VALUES
            (?, ?, ?, ?)
            """,
            (
                reel_id,
                user_id,
                reason,
                datetime.utcnow(),
            ),
        )

        return {
            "success": True,
            "message": "Report submitted."
        }


    # =====================================================
    # NOT INTERESTED
    # =====================================================

    def mark_not_interested(self, reel_id, user_id):

        exists = self.fetchone(
            """
            SELECT id
            FROM reel_not_interested
            WHERE reel_id = ?
            AND user_id = ?
            """,
            (
                reel_id,
                user_id,
            ),
        )

        if exists:

            return {
                "success": True
            }

        self.execute(
            """
            INSERT INTO reel_not_interested
            (
                reel_id,
                user_id,
                created_at
            )
            VALUES
            (?, ?, ?)
            """,
            (
                reel_id,
                user_id,
                datetime.utcnow(),
            ),
        )

        return {
            "success": True
        }


    # =====================================================
    # UI HELPERS
    # =====================================================

    def is_liked(self, reel_id, user_id):

        return self.has_liked(reel_id, user_id)


    def is_saved(self, reel_id, user_id):

        return self.has_saved(reel_id, user_id)


    def is_reposted(self, reel_id, user_id):

        return self.has_reposted(reel_id, user_id)


    def is_not_interested(self, reel_id, user_id):

        row = self.fetchone(
            """
            SELECT id
            FROM reel_not_interested
            WHERE reel_id = ?
            AND user_id = ?
            """,
            (
                reel_id,
                user_id,
            ),
        )

        return row is not None


    # =====================================================
    # COMPLETE REEL DATA
    # =====================================================

    def get_reel_state(self, reel_id, user_id):

        reel = self.get_reel(reel_id)

        if not reel:

            return None

        reel["liked"] = self.is_liked(reel_id, user_id)

        reel["saved"] = self.is_saved(reel_id, user_id)

        reel["reposted"] = self.is_reposted(reel_id, user_id)

        reel["not_interested"] = self.is_not_interested(reel_id, user_id)

        return reel
