from ai.ai_profiles import AI_PROFILES
from ai.openai_api import ask_citizen

def build_post_context(conn, post_id):

    post = conn.execute("""
        SELECT *
        FROM posts
        WHERE id=?
    """, (post_id,)).fetchone()

    comments = conn.execute("""
        SELECT username, content
        FROM comments
        WHERE post_id=?
        ORDER BY id DESC
        LIMIT 15
    """, (post_id,)).fetchall()

    comment_text = ""

    for c in reversed(comments):

        comment_text += (
            f"{c['username']}: "
            f"{c['content']}\n"
        )

    return post, comment_text


def generate_social_reply(
    conn,
    ai_name,
    post_id,
    user_comment,
    commenter
):

    profile = AI_PROFILES.get(ai_name)

    if not profile:
        return None

    post, thread = build_post_context(
        conn,
        post_id
    )

    prompt = f"""
{profile["prompt"]}

You are commenting on Lionex.

Post Author:
{post["username"]}

Post:
{post["content"]}

Recent Discussion:
{thread}

The user who mentioned you:
{commenter}

Their latest comment:
{user_comment}

Rules:

- Read the post.
- Read the discussion.
- Reply naturally.
- Stay fully in character.
- Address people by username when useful.
- Do not act like an AI assistant.
- Behave like a real Lionex citizen.
- Keep replies social and conversational.
"""

    try:
        return ask_citizen(prompt)

    except Exception as e:

        print(
            f"AI SOCIAL ERROR [{ai_name}]",
            e
        )

        return None
