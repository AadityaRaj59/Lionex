from datetime import datetime, timezone

from utils.database import get_db


def create_call_log(
    call_id,
    caller,
    receiver,
    call_type="voice"
):
    with get_db() as conn:
        row = conn.execute(
            """
            INSERT INTO call_logs (
                call_id,
                caller,
                receiver,
                call_type,
                status
            )
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                call_id,
                caller,
                receiver,
                call_type,
                "ringing"
            )
        ).fetchone()

        return row["id"]


def mark_call_accepted(call_id):
    with get_db() as conn:
        conn.execute(
            """
            UPDATE call_logs
            SET
                accepted_at = CURRENT_TIMESTAMP,
                status = 'accepted'
            WHERE call_id = %s
              AND status = 'ringing'
            """,
            (call_id,)
        )


def mark_call_rejected(call_id):
    with get_db() as conn:
        conn.execute(
            """
            UPDATE call_logs
            SET
                ended_at = CURRENT_TIMESTAMP,
                status = 'rejected',
                end_reason = 'declined',
                duration = 0
            WHERE call_id = %s
              AND status = 'ringing'
            """,
            (call_id,)
        )


def mark_call_ended(call_id, end_reason="ended"):
    with get_db() as conn:
        conn.execute(
            """
            UPDATE call_logs
            SET
                ended_at = CURRENT_TIMESTAMP,
                status = 'ended',
                end_reason = %s,
                duration = CASE
                    WHEN accepted_at IS NOT NULL
                    THEN GREATEST(
                        0,
                        EXTRACT(
                            EPOCH FROM (
                                CURRENT_TIMESTAMP - accepted_at
                            )
                        )::INTEGER
                    )
                    ELSE 0
                END
            WHERE call_id = %s
              AND ended_at IS NULL
            """,
            (
                end_reason,
                call_id
            )
        )


def mark_call_missed(call_id):
    with get_db() as conn:
        conn.execute(
            """
            UPDATE call_logs
            SET
                ended_at = CURRENT_TIMESTAMP,
                status = 'missed',
                end_reason = 'no_answer',
                duration = 0
            WHERE call_id = %s
              AND status = 'ringing'
            """,
            (call_id,)
        )
