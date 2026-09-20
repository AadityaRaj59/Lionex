import re

from ai.ai_profiles import AI_PROFILES
from ai.openai_api import ask_citizen
from ai.memory import (
    get_memory_text,
    save_memory
)
from utils.database import db
from services.encryption_service import decrypt_text
from services.encryption_service import decrypt_text


def get_dm_history(username, ai_name, limit=16):
    """
    Retrieve recent conversation between the user and AI.
    """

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

        decrypted_rows = []

        for row in reversed(rows):

            row = dict(row)

            try:
                row["content"] = decrypt_text(row["content"])

            except Exception as e:

                print(
                    f"[AI DM DECRYPT ERROR] sender={row['sender']} "
                    f"receiver={row['receiver']}:",
                    e
                )

                continue

            decrypted_rows.append(row)

        return decrypted_rows

    finally:
        conn.close()


def build_model_history(rows, username, ai_name):
    """
    Convert DB messages into actual chat roles.
    """

    history = []

    for row in rows:

        try:
            content = decrypt_text(row["content"])

        except Exception as e:
            print(
                f"[AI DM DECRYPT ERROR]:",
                e
            )
            continue

        content = (content or "").strip()

        if not content:
            continue

        if row["sender"] == username:
            history.append({
                "role": "user",
                "content": content
            })

        elif row["sender"] == ai_name:
            history.append({
                "role": "assistant",
                "content": content
            })

    return history


def save_explicit_memory(
    user_id,
    ai_name,
    username,
    message
):
    """
    Save an explicitly requested memory for ALL AI Citizens.

    If the user says:
        "remember that I like photography"

    the memory becomes available to:
        Nova
        Atlas
        Twinkle
        Rogue
    """

    if not user_id:
        return

    text = message.strip()

    patterns = [
        r"remember that (.+)",
        r"remember (.+)",
        r"save that (.+)",
        r"save (.+)",
        r"don't forget that (.+)",
        r"dont forget that (.+)",
        r"never forget that (.+)",
        r"keep in mind that (.+)"
    ]

    memory = None

    for pattern in patterns:
        match = re.search(
            pattern,
            text,
            flags=re.IGNORECASE
        )

        if match:
            memory = match.group(1).strip()
            break

    if not memory:
        return

    memory = memory.rstrip(" .!?")

    if len(memory) < 3:
        return

    if len(memory) > 500:
        memory = memory[:500].rstrip()

    # Save the same user memory for every AI Citizen.
    for citizen_name in AI_PROFILES:

        try:

            saved = save_memory(
                user_id=user_id,
                ai_name=citizen_name,
                memory=memory,
                importance=8
            )

            if saved:
                print(
                    f"AI MEMORY SAVED [{citizen_name}] "
                    f"{username}: {memory}"
                )

        except Exception as e:

            print(
                f"AI MEMORY SAVE ERROR "
                f"[{citizen_name}]:",
                e
            )


def generate_ai_reply(
    ai_name,
    user_message,
    username,
    user_id=None
):
    """
    Generate a natural AI Citizen DM response using:

    1. Personality
    2. Recent conversation
    3. Long-term memories
    4. Current message
    """

    profile = AI_PROFILES.get(ai_name)

    if not profile:
        return "Hey."

    # --------------------------------------------------
    # SHORT-TERM MEMORY
    # --------------------------------------------------

    rows = get_dm_history(
        username=username,
        ai_name=ai_name,
        limit=16
    )

    model_history = build_model_history(
        rows,
        username,
        ai_name
    )

    # The current user message has already been inserted
    # into messages by /api/send-message.
    #
    # Remove it because it will be supplied separately
    # as the current turn.
    if (
        model_history
        and model_history[-1]["role"] == "user"
        and model_history[-1]["content"] == user_message.strip()
    ):
        model_history.pop()

    # --------------------------------------------------
    # LONG-TERM MEMORY
    # --------------------------------------------------

    memory_text = ""

    if user_id:

        try:
            memory_text = get_memory_text(
                user_id=user_id,
                ai_name=ai_name,
                limit=20
            )

        except Exception as e:
            print(
                f"AI MEMORY READ ERROR [{ai_name}]:",
                e
            )

    if not memory_text:
        memory_text = "No long-term memories."

    # --------------------------------------------------
    # CURRENT CONVERSATION INSTRUCTION
    # --------------------------------------------------

    prompt = f"""
The user is {username}.

You are continuing an existing private conversation with this user.
This is NOT a new conversation.

Use the previous conversation turns as your primary short-term context.
Use long-term memories when they are relevant.

Do not restart the conversation.
Do not repeatedly greet or introduce yourself.
Do not ask generic onboarding questions.
Respond naturally to the user's current message.

Match the user's language and tone.
If they speak Hinglish, use natural Hinglish.
If they are casual, be casual.
If they joke, joke back.
If they are serious, respond seriously.

Stay completely in character as {ai_name}.

Current user message:
{user_message}

Reply naturally to this message.
"""

    try:

        reply = ask_citizen(
            prompt=prompt,
            personality=f"""
{profile["prompt"]}

LONG-TERM MEMORY ABOUT THIS USER:
{memory_text}

Use these memories naturally when relevant.
Never claim to remember something that is not provided here.
""",
            history=model_history
        )

        if not reply:
            return "Hmm."

        return reply.strip()

    except Exception as e:

        print(
            f"AI DM ERROR [{ai_name}]:",
            e
        )

        return "Sorry, my mind went blank for a second."
