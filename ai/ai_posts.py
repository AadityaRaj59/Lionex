import sqlite3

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

    conn = db()

    conn.execute("""
        INSERT INTO posts
        (
            author,
            username,
            content,
            type
        )
        VALUES (?, ?, ?, ?)
    """, (
        username,
        username,
        content,
        "ai"
    ))

    conn.commit()
    conn.close()

    print(f"✅ {username} posted successfully")


if __name__ == "__main__":

    create_ai_post("nova")
