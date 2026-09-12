import random

from ai.ai_posts import generate_post
from utils.database import db


AI_USERS = [
    "nova",
    "atlas",
    "twinkle",
    "rogue"
]


# =====================================
# CREATE AI POST
# =====================================

def create_ai_post(username):

    content = generate_post(username)

    conn = db()

    try:
        conn.execute(
            """
            INSERT INTO posts
            (
                author,
                username,
                content,
                type
            )
            VALUES (%s, %s, %s, %s)
            """,
            (
                username.capitalize(),
                username,
                content,
                "ai"
            )
        )

        conn.commit()

        print(
            f"{username} posted successfully"
        )

    finally:
        conn.close()


# =====================================
# RUN
# =====================================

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


# =====================================
# MAIN
# =====================================

if __name__ == "__main__":
    run()
