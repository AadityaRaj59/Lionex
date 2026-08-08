import random
import sqlite3
import time
from datetime import datetime

from ai.ai_profiles import AI_PROFILES
from ai.ai_posts import create_ai_post

def cleanup_expired_ai_posts():
    conn = sqlite3.connect("users.db")

    try:
        conn.execute("""
            DELETE FROM posts
            WHERE expires_at IS NOT NULL
            AND expires_at <= ?
            AND (
                type = 'ai'
                OR username IN (
                    'lionex_news',
                    'lionex_visuals'
                )
            )
        """, (
            datetime.now().isoformat(),
        ))

        conn.commit()

    finally:
        conn.close()


def ai_post_worker():

    print("AI Citizens worker started")

    time.sleep(600)

    while True:

        try:

            cleanup_expired_ai_posts()

            username = random.choice(
                list(AI_PROFILES.keys())
            )

            create_ai_post(username)

            print(
                f"AUTO POST: {username}"
            )

        except Exception as e:

            print(
                "AI POST ERROR:",
                e
            )

        time.sleep(2700)
