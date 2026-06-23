import random
import time

from ai.ai_profiles import AI_PROFILES
from ai.ai_posts import create_ai_post


def ai_post_worker():

    print("AI Citizens worker started")

    # First post after 10 minutes
    time.sleep(600)

    while True:

        try:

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

        # Next posts every 45 minutes
        time.sleep(2700)
