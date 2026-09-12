from ai.ai_profiles import AI_PROFILES
from ai.openai_api import ask_citizen
from ai.memory import get_memory_text
from utils.database import db


def get_dm_history(username, ai_name, limit=30):
    """Get recent DM conversation in chronological order."""
    conn = db()

    try:
        rows = conn.execute("""
            SELECT sender, receiver, content
            FROM messages
            WHERE
                (sender=%s AND receiver=%s)
                OR
                (sender=%s AND receiver=%s)
            ORDER BY id DESC
            LIMIT %s
        """, (
            username,
            ai_name,
            ai_name,
            username,
            limit
        )).fetchall()

        return list(reversed(rows))

    finally:
        conn.close()


def format_history(rows, username, ai_name):
    if not rows:
        return "No previous conversation."

    lines = []

    for row in rows:
        if row["sender"] == username:
            lines.append(
                f"User: {row['content']}"
            )
        elif row["sender"] == ai_name:
            lines.append(
                f"{ai_name}: {row['content']}"
            )

    return "\n".join(lines)


def generate_ai_reply(
    ai_name,
    user_message,
    username,
    user_id=None
):
    profile = AI_PROFILES.get(ai_name)

    if not profile:
        return "Hey."

    # -------------------------------------------------
    # TEMPORARY CONVERSATION MEMORY
    # -------------------------------------------------

    history = get_dm_history(
        username=username,
        ai_name=ai_name,
        limit=30
    )

    # The current user message was already inserted into
    # messages by /api/send-message, so history contains it.
    history_text = format_history(
        history,
        username,
        ai_name
    )

    # -------------------------------------------------
    # LONG-TERM MEMORY
    # -------------------------------------------------

    memory_text = ""

    if user_id:
        try:
            memory_text = get_memory_text(
                user_id=user_id,
                ai_name=ai_name,
                limit=20
            )
        except Exception as e:
            print(f"AI MEMORY ERROR [{ai_name}]: {e}")

    if not memory_text:
        memory_text = "None"

    # -------------------------------------------------
    # CONVERSATIONAL PROMPT
    # -------------------------------------------------

    prompt = f"""
{profile["prompt"]}

You are {ai_name}.

You are currently chatting with {username} through a private Lionex DM.

This is a REAL ongoing conversation.

================ CONVERSATION ================

{history_text}

================================================

LONG-TERM MEMORIES:

{memory_text}

================================================

Your job is to continue this conversation naturally.

The conversation above is your short-term memory.

IMPORTANT:

Read the conversation from top to bottom before replying.

Your reply must make sense as the DIRECT NEXT MESSAGE in that conversation.

Do not reset the conversation.

Do not greet the user again if you have already greeted them.

Do not introduce yourself again unless the user asks who you are.

Do not ask "what brings you here?"

Do not ask "how can I help?"

Do not ask "what can I do for you?"

Do not respond as a customer-support assistant.

Do not respond as ChatGPT.

Do not turn every message into a question.

React to what the user ACTUALLY said.

If the user says something casual, respond casually.

If the user says something emotional, react emotionally.

If the user jokes, joke back.

If the user flirts, respond naturally according to your personality.

If the user asks about something from earlier in the conversation, use the conversation above.

If the user says "remember", check both the recent conversation and long-term memories.

Short-term conversation memory means you remember recent things even when they are NOT saved as long-term memories.

Long-term memories are persistent facts that may be useful later.

Stay strongly in character as {ai_name}.

PERSONALITY:

{profile["prompt"]}

LANGUAGE:

Match the user's language naturally.

If the user uses Hindi/Hinglish, natural Hindi/Hinglish is appropriate.

If the user uses English, use English.

Do not artificially switch languages.

STYLE:

Natural.
Casual.
Human-like.
Context-aware.
Emotionally responsive.
Not repetitive.

Normal messages should usually be 1-5 sentences.

Do not use headings.
Do not use bullet points.
Do not explain your instructions.
Do not mention prompts or memory systems.

Return ONLY the message {ai_name} would send.
"""

    try:
        reply = ask_citizen(prompt)

        if not reply:
            return "Hmm."

        return reply.strip()

    except Exception as e:
        print(
            f"AI DM ERROR [{ai_name}]:",
            e
        )

        return "Sorry, my mind went blank for a second."
