from ai.ai_profiles import AI_PROFILES
from ai.openai_api import ask_citizen


def generate_ai_comment(ai_name, user_comment):

    profile = AI_PROFILES.get(ai_name)

    if not profile:
        return None

    prompt = f"""
{profile["prompt"]}

A user commented:

{user_comment}

Reply as a short social media comment.

Rules:

- Stay in character.
- Keep replies natural.
- Maximum 2 sentences.
- Do not write essays.
- Do not use markdown.
- Sound like a real user.
"""

    try:

        reply = ask_citizen(prompt)

        if not reply:
            return None

        return reply.strip()

    except Exception as e:

        print(
            f"AI Comment Error [{ai_name}]:",
            e
        )

        return None
