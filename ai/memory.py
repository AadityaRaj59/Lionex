import sqlite3

DB = "users.db"


def init_memory_db():

    conn = sqlite3.connect(DB)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS ai_memory (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER NOT NULL,

            ai_name TEXT NOT NULL,

            memory TEXT NOT NULL,

            importance INTEGER DEFAULT 1,

            use_count INTEGER DEFAULT 0,

            active INTEGER DEFAULT 1,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            last_used TIMESTAMP DEFAULT CURRENT_TIMESTAMP

        )
    """)

    conn.commit()
    conn.close()


def save_memory(
    user_id,
    ai_name,
    memory,
    importance=5
):

    if not memory:
        return False

    memory = memory.strip()

    if not memory:
        return False

    conn = sqlite3.connect(DB)

    existing = conn.execute(
        """
        SELECT id
        FROM ai_memory
        WHERE user_id=?
        AND ai_name=?
        AND memory=?
        AND active=1
        LIMIT 1
        """,
        (
            user_id,
            ai_name,
            memory
        )
    ).fetchone()

    if existing:

        conn.close()
        return False

    conn.execute(
        """
        INSERT INTO ai_memory
        (
            user_id,
            ai_name,
            memory,
            importance
        )
        VALUES (?, ?, ?, ?)
        """,
        (
            user_id,
            ai_name,
            memory,
            importance
        )
    )

    conn.commit()
    conn.close()

    return True


def get_memories(
    user_id,
    ai_name,
    limit=20
):

    conn = sqlite3.connect(DB)

    conn.row_factory = sqlite3.Row

    rows = conn.execute(
        """
        SELECT *
        FROM ai_memory
        WHERE user_id=?
        AND ai_name=?
        AND active=1
        ORDER BY
            importance DESC,
            last_used DESC
        LIMIT ?
        """,
        (
            user_id,
            ai_name,
            limit
        )
    ).fetchall()

    conn.close()

    return rows


def get_memory_text(
    user_id,
    ai_name,
    limit=20
):

    memories = get_memories(
        user_id,
        ai_name,
        limit
    )

    if not memories:
        return ""

    result = []

    for memory in memories:

        result.append(
            f"- {memory['memory']}"
        )

    return "\n".join(
        result
    )


def mark_memory_used(
    memory_id
):

    conn = sqlite3.connect(DB)

    conn.execute(
        """
        UPDATE ai_memory
        SET
            use_count = use_count + 1,
            last_used = CURRENT_TIMESTAMP
        WHERE id=?
        """,
        (
            memory_id,
        )
    )

    conn.commit()
    conn.close()


def remember(
    user_id,
    ai_name,
    memory,
    importance=5
):

    return save_memory(
        user_id=user_id,
        ai_name=ai_name,
        memory=memory,
        importance=importance
    )


def forget_memory(
    memory_id
):

    conn = sqlite3.connect(DB)

    conn.execute(
        """
        UPDATE ai_memory
        SET active=0
        WHERE id=?
        """,
        (
            memory_id,
        )
    )

    conn.commit()
    conn.close()


def forget_text(
    user_id,
    ai_name,
    text
):

    conn = sqlite3.connect(DB)

    conn.execute(
        """
        UPDATE ai_memory
        SET active=0
        WHERE user_id=?
        AND ai_name=?
        AND memory LIKE ?
        """,
        (
            user_id,
            ai_name,
            f"%{text}%"
        )
    )

    conn.commit()
    conn.close()


def clear_memories(
    user_id,
    ai_name
):

    conn = sqlite3.connect(DB)

    conn.execute(
        """
        UPDATE ai_memory
        SET active=0
        WHERE user_id=?
        AND ai_name=?
        """,
        (
            user_id,
            ai_name
        )
    )

    conn.commit()
    conn.close()


def cleanup_old_memories():

    conn = sqlite3.connect(DB)

    conn.execute(
        """
        DELETE FROM ai_memory
        WHERE
            importance <= 2
            AND use_count = 0
            AND created_at <= datetime(
                'now',
                '-30 days'
            )
        """
    )

    conn.commit()
    conn.close()


def get_memory_count(
    user_id,
    ai_name
):

    conn = sqlite3.connect(DB)

    count = conn.execute(
        """
        SELECT COUNT(*)
        FROM ai_memory
        WHERE user_id=?
        AND ai_name=?
        AND active=1
        """,
        (
            user_id,
            ai_name
        )
    ).fetchone()[0]

    conn.close()

    return count


init_memory_db()
