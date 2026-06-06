import sqlite3
import random

from ai.ai_posts import generate_post


AI_USERS = [
    "nova",
    "atlas",
    "twinkle",
    "rogue"
]


def create_ai_post(username):

    content = generate_post(username)

    conn = sqlite3.connect("users.db")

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
        username.capitalize(),
        username,
        content,
        "ai"
    ))

    conn.commit()
    conn.close()

    print(f"{username} posted successfully")


def run():

    for username in AI_USERS:

        chance = random.random()

        if username == "rogue":
            threshold = 0.60

        elif username == "nova":
            threshold = 0.40

        elif username == "twinkle":
            threshold = 0.35

        else:
            threshold = 0.25

        if chance < threshold:
            create_ai_post(username)


if __name__ == "__main__":
    run()
