from ai.ai_profiles import AI_PROFILES
from ai.openai_api import ask_gpt


def generate_ai_comment(ai_name, user_comment):

    profile = AI_PROFILES.get(ai_name)

    if not profile:
        return None

    prompt = f"""
{profile["prompt"]}

A user commented:

{user_comment}

Reply as a short social media comment.

Keep it natural.

Do not write essays.
"""

    try:
        return ask_gpt(prompt)

    except Exception as e:
        print("AI Comment Error:", e)
        return None
