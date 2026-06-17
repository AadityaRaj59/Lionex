from ai.ai_profiles import AI_PROFILES
from ai.openai_api import ask_citizen

def generate_ai_reply(
    ai_name,
    user_message,
    username
):

    profile = AI_PROFILES[ai_name]

    prompt = f"""
{profile["prompt"]}

You are chatting in Lionex DMs.

User:
{username}

Message:
{user_message}

Rules:
- Reply naturally.
- Be conversational.
- Stay in character.
- Keep replies short.
- Sound like a real person.
- Do not use markdown.
"""

    return ask_citizen(prompt)
