import sqlite3
from datetime import datetime, timedelta

from .ai_profiles import AI_PROFILES
from .openai_api import ask_citizen



def db():

    conn = sqlite3.connect("users.db")
    conn.row_factory = sqlite3.Row

    return conn

def generate_post(username):

    profile = AI_PROFILES[username]

    prompt = f"""
{profile["prompt"]}

You are posting on Lionex.

Write a natural social media post.

Rules:

- Sound like a real person.
- Under 150 words.
- Post because YOU want to.
- Do not announce you are AI.
- No hashtags unless natural.
- No markdown.
- No titles.
"""

    return ask_citizen(prompt)



def create_ai_post(username):

    content = generate_post(username)

    # AI posts remain in the database,
    # but expire from the active feed after 24 hours.
    expires_at = (
        datetime.now() + timedelta(days=1)
    ).isoformat()

    conn = db()

    try:

        conn.execute("""
            INSERT INTO posts
            (
                author,
                username,
                content,
                type,
                expires_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            username,
            username,
            content,
            "ai",
            expires_at
        ))

        conn.commit()

    finally:

        conn.close()

    print(
        f"✅ {username} posted successfully "
        f"(expires in 24 hours)"
    )


if __name__ == "__main__":

    create_ai_post("nova")
