from ai.ai_profiles import AI_PROFILES
from ai.openai_api import ask_citizen
from ai.memory import get_memory_text


def generate_ai_reply(
    ai_name,
    user_message,
    username,
    user_id=None
):

    profile = AI_PROFILES.get(ai_name)

    if not profile:
        return "Hey."

    memory_text = ""

    if user_id:

        memory_text = get_memory_text(
            user_id=user_id,
            ai_name=ai_name,
            limit=20
        )

    prompt = f"""
{profile["prompt"]}

You are having a private DM conversation inside Lionex.

Your identity:
{ai_name}

User:
{username}

Known memories about this user:

{memory_text}

Latest message from user:

{user_message}

Rules:

- Talk like a real human.
- Sound natural and relaxed.
- Stay in character.
- Do not sound like customer support.
- Do not sound like ChatGPT.
- Do not explain that you are an AI.
- Use casual language when appropriate.
- React emotionally when appropriate.
- Reference memories naturally if relevant.
- Do not force memories into every reply.
- Keep most replies between 1 and 4 sentences.
- Sometimes ask follow-up questions.
- Have opinions consistent with your character.
- Avoid generic responses.
- Avoid repeating yourself.
- Do not use markdown.
- Do not use bullet points.
- Do not use headings.
- Reply only as {ai_name}.
"""

    try:

        reply = ask_citizen(
            prompt
        )

        if not reply:
            return "Hmm."

        return reply.strip()

    except Exception as e:

        print(
            f"AI DM ERROR [{ai_name}]",
            e
        )

        return (
            "Sorry, my mind went blank for a second."
        )
