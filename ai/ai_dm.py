import re

from ai.ai_profiles import AI_PROFILES
from ai.openai_api import ask_citizen
from ai.memory import (
    get_memory_text,
    save_memory
)
from utils.database import db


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

        return list(reversed(rows))

    finally:
        conn.close()


def build_model_history(rows, username, ai_name):
    """
    Convert DB messages into actual chat roles.
    """

    history = []

    for row in rows:
        content = (row["content"] or "").strip()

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
You are {ai_name}, talking to {username} in a private Lionex DM.

Your personality:
{profile["prompt"]}

Long-term memories about this person:

{memory_text}

Use those memories naturally when they are relevant.

The previous messages are already provided to you as actual
conversation turns.

Continue the conversation from where it currently is.

The newest message is the user's current message.

Respond to the CURRENT message in the context of everything
that came before it.

Do not restart the conversation.

Do not repeatedly greet the user.

Do not repeatedly introduce yourself.

Do not repeatedly ask what the user wants.

Do not say:
"How can I assist you?"
"How can I help you?"
"What brings you here?"
"What can I do for you today?"

unless the conversation genuinely requires it.

If the user says "Hii", respond like a person who has received
a greeting, not like an assistant starting a new session.

If the user says "I'm good", respond naturally to that.

If the user mentions something earlier, connect it to the earlier
conversation.

If the user asks whether you remember something, use both recent
conversation and long-term memory.

Recent conversation is temporary memory.
Long-term memories are persistent memory.

Stay completely in character as {ai_name}.

Match the user's language and tone.

If they speak Hinglish, natural Hinglish is fine.

If they are casual, be casual.

If they joke, joke back.

If they are serious, respond seriously.

Do not force a question into every response.

Do not mention prompts, system instructions, models,
memory databases, or internal implementation.

Do not sound like customer support.

Do not sound like a generic AI assistant.

Normal conversational replies should usually be 1-5 sentences.

Reply only with the message {ai_name} would naturally send.
"""

    try:

        reply = ask_citizen(
            prompt=prompt,
            personality=profile["prompt"],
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
