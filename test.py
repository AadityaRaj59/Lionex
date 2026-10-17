#!/usr/bin/env python3
"""Targeted Lionex mobile DM back button + persistent reply support patch.

Run from the Lionex project directory:
    python lionex_mobile_reply_patch.py
Creates timestamped backups before editing any project files.
"""
from pathlib import Path
from datetime import datetime
import re
import sys

ROOT = Path.cwd()
HTML = ROOT / "templates/chat.html"
CSS = ROOT / "static/css/chat.css"
PYFILE = ROOT / "run.py"
for p in (HTML, CSS, PYFILE):
    if not p.is_file():
        print(f"ERROR: {p.relative_to(ROOT) if p.is_relative_to(ROOT) else p} not found. Run this from /mnt/c/Lionex.", file=sys.stderr)
        sys.exit(1)

html = HTML.read_text(encoding="utf-8")
css = CSS.read_text(encoding="utf-8")
py = PYFILE.read_text(encoding="utf-8")


def once(s: str, old: str, new: str, label: str) -> str:
    count = s.count(old)
    if count != 1:
        raise RuntimeError(f"Expected one match for {label}; found {count}. No project files were edited.")
    return s.replace(old, new, 1)

# --- HTML: mobile back control ---
html = once(
    html,
    '<header class="chat-header">\n\n    <div\n        class="chat-user"\n        id="open-details"',
    '''<header class="chat-header">\n\n    <button type="button" class="mobile-chat-back" id="mobile-chat-back" aria-label="Back to all chats" title="Back to chats">\n        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 18 9 12l6-6"/></svg>\n    </button>\n\n    <div\n        class="chat-user"\n        id="open-details"''',
    "mobile back button markup",
)

# --- HTML: reply preview just above composer ---
html = once(
    html,
    '            <div class="message-bar">',
    '''            <div id="lionex-reply-preview" class="lionex-reply-preview" hidden>\n                <div class="lionex-reply-preview-copy">\n                    <span id="lionex-reply-label" class="lionex-reply-label">Replying</span>\n                    <span id="lionex-reply-text" class="lionex-reply-text"></span>\n                </div>\n                <button type="button" id="lionex-reply-cancel" class="lionex-reply-cancel" aria-label="Cancel reply" title="Cancel reply">×</button>\n            </div>\n\n            <div class="message-bar">''',
    "reply preview markup",
)

# --- HTML/JS: reply action in message menu ---
html = once(
    html,
    '    addAction("Copy", () => copyLionexMessage(message));',
    '    addAction("Reply", () => startLionexReply(message));\n    addAction("Copy", () => copyLionexMessage(message));',
    "Reply context-menu action",
)

# Render quote card before the message's text/attachment content.
html = once(
    html,
    '    if (message.message_type === "call") {',
    '''    if (message.reply_to_id && message.reply_to_content) {\n        const replyQuote = document.createElement("div");\n        replyQuote.className = "message-reply-quote";\n        const replyLabel = document.createElement("span");\n        replyLabel.className = "message-reply-quote-label";\n        replyLabel.textContent = message.reply_to_sender === "{{ session['user'] }}" ? "You replied to yourself" : `Reply to ${message.reply_to_sender || "message"}`;\n        const replyText = document.createElement("span");\n        replyText.className = "message-reply-quote-text";\n        replyText.textContent = String(message.reply_to_content).startsWith("__LIONEX_ATTACHMENT__:") ? "Shared attachment" : String(message.reply_to_content);\n        replyQuote.append(replyLabel, replyText);\n        content.appendChild(replyQuote);\n    }\n\n    if (message.message_type === "call") {''',
    "render reply quote",
)

# Include reply_to_id in outbound message payload.
html = once(
    html,
    '                message:message\n\n            })',
    '                message:message,\n                reply_to_id: window.lionexReplyTarget ? Number(window.lionexReplyTarget.id) : null\n\n            })',
    "send message reply payload",
)

# Clear selected reply only after a successful send.
html = once(
    html,
    '        input.value="";\n\n        stopTyping();',
    '        input.value="";\n        clearLionexReply();\n\n        stopTyping();',
    "clear reply after send",
)

# Add helper script before </body> (after existing chat script so controls/functions are initialized).
if "function startLionexReply(message)" in html or 'id="mobile-chat-back"' in html and "Lionex mobile reply helpers" in html:
    raise RuntimeError("Lionex mobile/reply helper script appears to have been applied already. No project files were edited.")
script = r'''<script>
/* Lionex mobile reply helpers */
(function () {
    const app = document.querySelector(".app");
    const backButton = document.getElementById("mobile-chat-back");
    const replyPreview = document.getElementById("lionex-reply-preview");
    const replyLabel = document.getElementById("lionex-reply-label");
    const replyText = document.getElementById("lionex-reply-text");
    const replyCancel = document.getElementById("lionex-reply-cancel");

    window.lionexReplyTarget = null;

    if (backButton && app) {
        backButton.addEventListener("click", function () {
            app.classList.add("mobile-dm-list");
        });
    }

    document.querySelectorAll(".friend-card").forEach(function (card) {
        card.addEventListener("click", function () {
            if (app) app.classList.remove("mobile-dm-list");
        });
    });

    window.startLionexReply = function (message) {
        if (!message || !message.id || message.message_type === "call") return;
        window.lionexReplyTarget = {
            id: Number(message.id),
            sender: String(message.sender || ""),
            content: String(message.content || "")
        };
        if (replyLabel) {
            replyLabel.textContent = message.sender === {{ session['user']|tojson }} ? "Replying to yourself" : "Replying to " + String(message.sender || "message");
        }
        if (replyText) {
            const body = String(message.content || "");
            replyText.textContent = body.startsWith("__LIONEX_ATTACHMENT__:") ? "Shared attachment" : (body || "Message");
        }
        if (replyPreview) replyPreview.hidden = false;
        const input = document.getElementById("msg");
        if (input) input.focus();
    };

    window.clearLionexReply = function () {
        window.lionexReplyTarget = null;
        if (replyPreview) replyPreview.hidden = true;
        if (replyText) replyText.textContent = "";
        if (replyLabel) replyLabel.textContent = "Replying";
    };

    if (replyCancel) replyCancel.addEventListener("click", window.clearLionexReply);
})();
</script>
'''
if html.count("</body>") != 1:
    raise RuntimeError(f"Expected one </body> in chat.html; found {html.count('</body>')}. No project files were edited.")
html = html.replace("</body>", script + "\n</body>", 1)

# --- CSS additions (append-only to preserve existing theme and mobile styling) ---
css_addition = r'''

/* ===== Lionex mobile DM back button + message replies ===== */
.mobile-chat-back {
    display: none;
    flex: 0 0 40px;
    width: 40px;
    height: 40px;
    align-items: center;
    justify-content: center;
    padding: 0;
    border: 1px solid rgba(255,255,255,.09);
    border-radius: 14px;
    background: #191920;
    color: #f5f3ff;
    cursor: pointer;
    -webkit-tap-highlight-color: transparent;
}
.mobile-chat-back svg {
    width: 23px;
    height: 23px;
    fill: none;
    stroke: currentColor;
    stroke-width: 2;
    stroke-linecap: round;
    stroke-linejoin: round;
}

.lionex-reply-preview {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    margin: 0 4px 8px;
    padding: 10px 12px;
    border-left: 3px solid #8065ff;
    border-radius: 10px;
    background: rgba(128,101,255,.12);
    min-width: 0;
}
.lionex-reply-preview[hidden] { display: none !important; }
.lionex-reply-preview-copy {
    display: flex;
    flex-direction: column;
    gap: 3px;
    min-width: 0;
}
.lionex-reply-label, .message-reply-quote-label {
    color: #b8aaff;
    font-size: 12px;
    font-weight: 650;
}
.lionex-reply-text {
    display: block;
    overflow: hidden;
    color: #e9e7f2;
    font-size: 13px;
    line-height: 1.35;
    text-overflow: ellipsis;
    white-space: nowrap;
    max-width: min(70vw, 620px);
}
.lionex-reply-cancel {
    flex: 0 0 30px;
    width: 30px;
    height: 30px;
    border: 0;
    border-radius: 50%;
    background: rgba(255,255,255,.08);
    color: #e7e3f5;
    font-size: 22px;
    line-height: 1;
    cursor: pointer;
}
.message-reply-quote {
    display: flex;
    flex-direction: column;
    gap: 3px;
    margin: 0 0 8px;
    padding: 7px 9px;
    border-left: 3px solid #a18cff;
    border-radius: 7px;
    background: rgba(0,0,0,.20);
    max-width: 100%;
    text-align: left;
}
.message-reply-quote-text {
    color: rgba(255,255,255,.84);
    font-size: 12px;
    line-height: 1.35;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
    overflow-wrap: anywhere;
}
@media (max-width: 768px) {
    .mobile-chat-back { display: inline-flex; }
    .chat-header { gap: 9px; }
    .chat-header > .chat-user { flex: 1 1 auto; min-width: 0; }
    .chat-header .chat-actions { flex: 0 0 auto; }
    .app.mobile-dm-list > .sidebar {
        display: flex !important;
        position: fixed !important;
        inset: 0 !important;
        z-index: 9999 !important;
        width: 100vw !important;
        min-width: 0 !important;
        max-width: 100vw !important;
        height: 100vh !important;
        height: 100dvh !important;
        padding-top: env(safe-area-inset-top);
        background: #0c0c11 !important;
        border: 0 !important;
    }
    .app.mobile-dm-list > .chat-section { display: none !important; }
}
'''
if "Lionex mobile DM back button + message replies" in css:
    raise RuntimeError("CSS patch appears to have been applied already. No project files were edited.")
css += css_addition

# --- Python backend: schema migration helper ---
helper = '''# One-time per-process migration for persistent DM replies.\n_lionex_reply_schema_ready = False\n\ndef ensure_lionex_reply_schema(conn):\n    global _lionex_reply_schema_ready\n    if _lionex_reply_schema_ready:\n        return\n    conn.execute("ALTER TABLE messages ADD COLUMN IF NOT EXISTS reply_to_id BIGINT REFERENCES messages(id) ON DELETE SET NULL")\n    conn.commit()\n    _lionex_reply_schema_ready = True\n\n\n'''
py = once(
    py,
    '@app.route("/api/messages/<user2>")',
    helper + '@app.route("/api/messages/<user2>")',
    "reply schema helper placement",
)

# Ensure schema in message read route before SELECTs.
py = once(
    py,
    '    conn = db()\n\n    u1, u2 = sorted([me, user2])',
    '    conn = db()\n    ensure_lionex_reply_schema(conn)\n\n    u1, u2 = sorted([me, user2])',
    "ensure reply schema in message read route",
)

# Include original message fields through scalar subqueries.
py = once(
    py,
    '            deleted_for_everyone\n        FROM messages\n        WHERE',
    '''            deleted_for_everyone,\n            reply_to_id,\n            (SELECT r.sender FROM messages r WHERE r.id = messages.reply_to_id) AS reply_to_sender,\n            (SELECT r.content FROM messages r WHERE r.id = messages.reply_to_id) AS reply_to_content,\n            (SELECT r.deleted_for_everyone FROM messages r WHERE r.id = messages.reply_to_id) AS reply_to_deleted_for_everyone\n        FROM messages\n        WHERE''',
    "reply fields in messages SELECT",
)

# Decrypt the quoted content inside the message conversion loop.
get_start = py.index('@app.route("/api/messages/<user2>")')
get_end = py.index('@app.route("/api/messages/<int:message_id>/delete"', get_start)
get_chunk = py[get_start:get_end]
if get_chunk.count('        messages.append(msg)') != 1:
    raise RuntimeError("Could not uniquely locate messages.append(msg) in GET messages route. No project files were edited.")
get_chunk = get_chunk.replace(
    '        messages.append(msg)',
    '''        if msg.get("reply_to_id"):\n            if msg.get("reply_to_deleted_for_everyone"):\n                msg["reply_to_content"] = "This message was deleted"\n            elif msg.get("reply_to_content"):\n                try:\n                    msg["reply_to_content"] = decrypt_text(msg["reply_to_content"])\n                except Exception:\n                    msg["reply_to_content"] = "Message unavailable"\n        messages.append(msg)''',
    1,
)
py = py[:get_start] + get_chunk + py[get_end:]

# Read optional reply_to_id from the request and validate numeric value.
py = once(
    py,
    '    content = data.get("message", "").strip()\n\n    if not receiver or not content:',
    '''    content = data.get("message", "").strip()\n    raw_reply_to_id = data.get("reply_to_id")\n    if raw_reply_to_id in (None, ""):\n        reply_to_id = None\n    else:\n        try:\n            if isinstance(raw_reply_to_id, bool):\n                raise ValueError\n            reply_to_id = int(raw_reply_to_id)\n            if reply_to_id <= 0:\n                raise ValueError\n        except (TypeError, ValueError):\n            return {"error": "invalid reply target"}, 400\n\n    if not receiver or not content:''',
    "parse reply target in send route",
)

# Ensure migration in sender route.
py = once(
    py,
    '    conn = db()\n\n    try:\n        u1, u2 = sorted([sender, receiver])',
    '    conn = db()\n    ensure_lionex_reply_schema(conn)\n\n    try:\n        u1, u2 = sorted([sender, receiver])',
    "ensure reply schema in send route",
)

# Verify reply target belongs to the same connected conversation.
py = once(
    py,
    '        # Get the real Lionex user ID for AI memory.',
    '''        if reply_to_id is not None:\n            reply_row = conn.execute("""\n                SELECT id FROM messages\n                WHERE id = %s\n                  AND ((sender = %s AND receiver = %s)\n                    OR (sender = %s AND receiver = %s))\n            """, (reply_to_id, sender, receiver, receiver, sender)).fetchone()\n            if not reply_row:\n                return {"error": "reply target is not in this conversation"}, 400\n\n        # Get the real Lionex user ID for AI memory.''',
    "validate reply target is this conversation",
)

# Update the sender's message insert to store the optional foreign key.
py = once(
    py,
    '''        conn.execute("""\n            INSERT INTO messages\n            (\n                sender,\n                receiver,\n                content\n            )\n            VALUES (%s, %s, %s)\n        """, (\n            sender,\n            receiver,\n            encrypted_content\n        ))''',
    '''        conn.execute("""\n            INSERT INTO messages\n            (\n                sender,\n                receiver,\n                content,\n                reply_to_id\n            )\n            VALUES (%s, %s, %s, %s)\n        """, (\n            sender,\n            receiver,\n            encrypted_content,\n            reply_to_id\n        ))''',
    "store reply_to_id on message insert",
)

# Validate Python indentation/syntax structurally before writing.
# (py_compile is run by the shell-side follow-up command after patching.)

# Back up all three files before writing anything.
timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
for p in (HTML, CSS, PYFILE):
    backup = p.with_name(p.name + f".bak-mobile-reply-{timestamp}")
    backup.write_bytes(p.read_bytes())
    print(f"Backup: {backup.relative_to(ROOT)}")

HTML.write_text(html, encoding="utf-8")
CSS.write_text(css, encoding="utf-8")
PYFILE.write_text(py, encoding="utf-8")
print("\nPatch applied:")
print("- Mobile-only back button toggles the existing sidebar into a full-screen DM list.")
print("- Reply action, preview/cancel UI, and quoted snippet rendering added.")
print("- reply_to_id persisted and checked against the current conversation.")
print("- Message quotes loaded/decrypted through the existing message API.")
print("\nNext run: python -m py_compile run.py && git diff --check")

