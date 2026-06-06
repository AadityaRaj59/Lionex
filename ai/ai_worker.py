import random
import time

from ai.ai_profiles import AI_PROFILES
from ai.ai_posts import create_ai_post


def ai_post_worker():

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

        # PRODUCTION MODE
        time.sleep(
            random.randint(
                1800,  # 30 minutes
                7200   # 2 hours
            )
        )
