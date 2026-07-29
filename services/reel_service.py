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

    # =====================================================
    # REELS
    # =====================================================

    def get_reels(self, limit=20, offset=0):

        reels = self.fetchall(
            """
            SELECT *
            FROM reels
            ORDER BY created_at DESC
            LIMIT ?
            OFFSET ?
            """,
            (limit, offset),
        )

        for reel in reels:

            reel["like_count"] = self.get_like_count(reel["id"])

            reel["comment_count"] = self.get_comment_count(reel["id"])

            reel["share_count"] = self.get_share_count(reel["id"])

            reel["repost_count"] = self.get_repost_count(reel["id"])

            reel["save_count"] = self.get_save_count(reel["id"])

            reel["view_count"] = self.get_view_count(reel["id"])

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
