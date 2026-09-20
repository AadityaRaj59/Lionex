from flask import (
    render_template
)

from root.auth import require_root
from services.encryption_service import decrypt_text


def register_message_routes(root_bp):

    # ================= ALL MESSAGES =================

    @root_bp.route("/root/messages")
    @require_root
    def root_messages():

        from utils.database import db

        conn = db()

        messages = conn.execute("""
            SELECT *
            FROM messages
            ORDER BY id DESC
        """).fetchall()

        enriched_messages = []

        for msg in messages:

            try:
                decrypted_content = decrypt_text(
                    msg["content"]
                ) if msg["content"] else ""

            except Exception as e:
                print(
                    f"[ROOT MESSAGE DECRYPT ERROR] message_id={msg['id']}:",
                    e
                )
                decrypted_content = "[Unable to decrypt message]"

            enriched_messages.append({

                "id": msg["id"],

                "sender": msg["sender"],

                "receiver": msg["receiver"],

                "content": decrypted_content,

                # ================= FUTURE SUPPORT =================

                # Images sent in DM
                "image": msg["image"]
                    if "image" in msg.keys()
                    else None,

                # Voice Notes
                "audio": msg["audio"]
                    if "audio" in msg.keys()
                    else None,

                # Videos
                "video": msg["video"]
                    if "video" in msg.keys()
                    else None,

                # Files / Documents
                "file": msg["file"]
                    if "file" in msg.keys()
                    else None,

                # Future AI Generated Assets
                "asset_type": msg["asset_type"]
                    if "asset_type" in msg.keys()
                    else None,

                # Timestamp
                "created_at": msg["created_at"]
                    if "created_at" in msg.keys()
                    else None
            })

        conn.close()

        return render_template(
            "root/messages.html",
            messages=enriched_messages
        )

    # ================= CONVERSATION VIEW =================

    @root_bp.route(
        "/root/messages/<user1>/<user2>"
    )
    @require_root
    def root_conversation(
        user1,
        user2
    ):

        from utils.database import db

        conn = db()

        messages = conn.execute("""
            SELECT *
            FROM messages
            WHERE
            (
                sender=%s
                AND receiver=%s
            )
            OR
            (
                sender=%s
                AND receiver=%s
            )
            ORDER BY id ASC
        """, (
            user1,
            user2,
            user2,
            user1
        )).fetchall()

        conversation = []

        for msg in messages:

            try:
                decrypted_content = decrypt_text(
                    msg["content"]
                ) if msg["content"] else ""

            except Exception as e:
                print(
                    f"[ROOT CONVERSATION DECRYPT ERROR] message_id={msg['id']}:",
                    e
                )
                decrypted_content = "[Unable to decrypt message]"

            conversation.append({

                "id": msg["id"],

                "sender": msg["sender"],

                "receiver": msg["receiver"],

                "content": decrypted_content,

                # Future DM Attachments

                "image": msg["image"]
                    if "image" in msg.keys()
                    else None,

                "audio": msg["audio"]
                    if "audio" in msg.keys()
                    else None,

                "video": msg["video"]
                    if "video" in msg.keys()
                    else None,

                "file": msg["file"]
                    if "file" in msg.keys()
                    else None,

                "asset_type": msg["asset_type"]
                    if "asset_type" in msg.keys()
                    else None,

                "created_at": msg["created_at"]
                    if "created_at" in msg.keys()
                    else None
            })

        conn.close()

        return render_template(
            "root/conversation.html",
            user1=user1,
            user2=user2,
            messages=conversation
        )
