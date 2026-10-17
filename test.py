#!/usr/bin/env python3
"""Safely refresh Lionex's DM inbox toward a premium, story-led desktop/mobile layout.

Run from the Lionex project root. Creates timestamped backups before modifying files.
"""
from __future__ import annotations

import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path.cwd()
HTML_PATH = ROOT / "templates" / "chat.html"
CSS_PATH = ROOT / "static" / "css" / "chat.css"
RUN_PATH = ROOT / "run.py"

for required in (HTML_PATH, CSS_PATH, RUN_PATH):
    if not required.is_file():
        sys.exit(f"ERROR: Required file not found: {required}\nRun this script from the Lionex project root.")

html = HTML_PATH.read_text(encoding="utf-8")
css = CSS_PATH.read_text(encoding="utf-8")
run = RUN_PATH.read_text(encoding="utf-8")
originals = {HTML_PATH: html, CSS_PATH: css, RUN_PATH: run}

# --- Helpers -----------------------------------------------------------------
def matching_outer_endif(source: str, opening_pos: int):
    """Find the endif for an opening Jinja if tag; report if an outer else exists."""
    tag_re = re.compile(r"{%\s*(if\b.*?|else|elif\b.*?|endif)\s*%}", re.S)
    depth = 0
    outer_else = False
    first = True
    for match in tag_re.finditer(source, opening_pos):
        tag = match.group(1).strip()
        if tag.startswith("if"):
            depth += 1
            first = False
        elif tag.startswith("endif"):
            depth -= 1
            if depth == 0:
                return match.start(), match.end(), outer_else
        elif depth == 1 and (tag == "else" or tag.startswith("elif")):
            outer_else = True
    raise ValueError("Could not find closing {% endif %} for the outer {% if user2 %} block.")


def latest_message_helpers() -> str:
    return r'''    # LIONEX DM INBOX METADATA: current story rings + true latest-message previews.
    stories = []
    inbox_meta_conn = db()
    try:
        try:
            _story_rows = inbox_meta_conn.execute("""
                SELECT
                    s.id, s.username, s.media_type, s.media_path,
                    s.created_at, s.expires_at, u.name, u.profile_pic,
                    CASE WHEN sv.id IS NULL THEN 0 ELSE 1 END AS viewed
                FROM stories s
                LEFT JOIN users u ON u.username = s.username
                LEFT JOIN story_views sv
                    ON sv.story_id = s.id AND sv.username = %s
                WHERE s.expires_at > %s
                ORDER BY s.created_at DESC
            """, (session["user"], datetime.now().isoformat())).fetchall()
            stories = [dict(_story) for _story in _story_rows]
        except Exception as _story_error:
            try:
                inbox_meta_conn.rollback()
            except Exception:
                pass
            print("[LIONEX DM INBOX] Unable to load story strip:", _story_error)
            stories = []

        for _friend in friends:
            try:
                _friend_name = _friend.get("username") if hasattr(_friend, "get") else _friend["username"]
                if not _friend_name:
                    continue
                _latest = inbox_meta_conn.execute("""
                    SELECT id, sender, receiver, content, created_at, seen,
                           deleted_for_everyone
                    FROM messages
                    WHERE (
                        sender = %s AND receiver = %s AND sender_deleted = 0
                    ) OR (
                        sender = %s AND receiver = %s AND receiver_deleted = 0
                    )
                    ORDER BY id DESC
                    LIMIT 1
                """, (session["user"], _friend_name, _friend_name, session["user"])).fetchone()

                if not _latest:
                    _friend["last_message_time_display"] = ""
                    continue

                _latest = dict(_latest)
                _friend["last_message_at"] = _latest.get("created_at")
                _when = _latest.get("created_at")
                if hasattr(_when, "strftime"):
                    _friend["last_message_time_display"] = _when.strftime("%I:%M %p").lstrip("0")
                elif _when:
                    _friend["last_message_time_display"] = str(_when)[:16]
                else:
                    _friend["last_message_time_display"] = ""

                if _latest.get("deleted_for_everyone"):
                    _preview = "This message was deleted"
                else:
                    _stored_content = str(_latest.get("content") or "")
                    try:
                        _preview = decrypt_text(_stored_content)
                    except Exception:
                        _preview = _stored_content
                    _preview = str(_preview or "").strip()

                    _attachment_prefix = "__LIONEX_ATTACHMENT__:"
                    if _preview.startswith(_attachment_prefix):
                        try:
                            _attachment = json.loads(_preview[len(_attachment_prefix):])
                        except Exception:
                            _attachment = {}
                        _kind = str(_attachment.get("kind") or "").lower()
                        _preview = {
                            "image": "Sent a photo",
                            "photo": "Sent a photo",
                            "video": "Sent a video",
                            "audio": "Sent a voice message",
                            "voice": "Sent a voice message",
                            "voice_note": "Sent a voice message",
                            "file": "Sent a file",
                            "document": "Sent a file",
                            "gif": "Sent a GIF",
                        }.get(_kind, "Sent an attachment")
                    elif "giphy.com" in _preview.lower() or "media.giphy" in _preview.lower():
                        _preview = "Sent a GIF"
                    elif re.match(r"^https?://.+\.(png|jpe?g|webp)(\?.*)?$", _preview, re.I):
                        _preview = "Sent a photo"
                    else:
                        _lower_preview = _preview.lower()
                        if "missed call" in _lower_preview:
                            _preview = "Missed call"
                        elif "outgoing video call" in _lower_preview or "video call" in _lower_preview:
                            _preview = "Video call"
                        elif "outgoing voice call" in _lower_preview or "voice call" in _lower_preview:
                            _preview = "Voice call"
                        elif len(_preview) > 100:
                            _preview = _preview[:97].rstrip() + "…"

                _sender = str(_latest.get("sender") or "")
                if _sender == session["user"] and _preview != "This message was deleted":
                    _preview = "You: " + _preview
                _friend["last_message"] = _preview
                _friend["last_message_sender"] = _sender
                _friend["last_message_seen"] = bool(_latest.get("seen"))
            except Exception as _preview_error:
                try:
                    inbox_meta_conn.rollback()
                except Exception:
                    pass
                print("[LIONEX DM INBOX] Unable to build latest preview:", _preview_error)
                try:
                    _friend["last_message_time_display"] = ""
                except Exception:
                    pass
    finally:
        inbox_meta_conn.close()
'''

# --- run.py: add inbox story data + real latest-message previews --------------
route_start = run.find("def chat_user(user2):")
if route_start < 0:
    sys.exit("ERROR: Could not find def chat_user(user2): in run.py; no files changed.")
next_route_match = re.search(r"(?m)^@app\.route\s*\(", run[route_start + 1 :])
route_end = route_start + 1 + next_route_match.start() if next_route_match else len(run)
route_block = run[route_start:route_end]

if "# LIONEX DM INBOX METADATA:" not in route_block:
    render_match = re.search(r"(?m)^\s*return\s+render_template\s*\(", route_block)
    if not render_match:
        sys.exit("ERROR: Couldn't find chat.html render call inside chat_user(); no files changed.")
    insert_at = render_match.start()
    # Ensure JSON support for parsing attachment metadata.
    if not re.search(r"(?m)^import\s+json\b|^from\s+json\s+import\b", run):
        import_match = re.search(r"(?m)^(?:import\s+\w+|from\s+\S+\s+import\s+\S+)", run)
        if import_match:
            run = run[:import_match.start()] + "import json\n" + run[import_match.start():]
            shift = len("import json\n")
            route_start += shift
            route_end += shift
            route_block = run[route_start:route_end]
            render_match = re.search(r"(?m)^\s*return\s+render_template\s*\(", route_block)
            insert_at = render_match.start()
        else:
            sys.exit("ERROR: Couldn't place json import safely; no files changed.")
    run = run[:route_start + insert_at] + latest_message_helpers() + "\n" + run[route_start + insert_at:]
    route_start = run.find("def chat_user(user2):")
    next_route_match = re.search(r"(?m)^@app\.route\s*\(", run[route_start + 1 :])
    route_end = route_start + 1 + next_route_match.start() if next_route_match else len(run)
    route_block = run[route_start:route_end]

# Pass stories to chat.html if not already passed.
render_call_match = re.search(r"render_template\s*\(\s*[\"']chat\.html[\"']", route_block)
if not render_call_match:
    sys.exit("ERROR: Could not locate render_template(... 'chat.html' ...) in chat_user(); no files changed.")
render_call_pos = render_call_match.start()
if "stories=stories" not in route_block[render_call_pos:]:
    friend_context = route_block.find("friends=friends,", render_call_pos)
    if friend_context < 0:
        sys.exit("ERROR: Could not locate friends=friends, in chat.html context; no files changed.")
    absolute = route_start + friend_context + len("friends=friends,")
    run = run[:absolute] + "\n        stories=stories," + run[absolute:]

# --- chat.html: app state classes, desktop rail, story strip, back button -----
if '<div class="app">' in html:
    html = html.replace(
        '<div class="app">',
        '<div class="app{% if user2 %} has-open-chat{% else %} has-inbox-only{% endif %}">',
        1,
    )
elif 'has-open-chat' not in html or 'has-inbox-only' not in html:
    sys.exit('ERROR: Could not safely identify the app wrapper <div class="app">; no files changed.')

if 'class="dm-nav-rail"' not in html:
    sidebar_anchor = '<aside class="sidebar">'
    if sidebar_anchor not in html:
        sys.exit("ERROR: Could not find sidebar anchor in chat.html; no files changed.")
    rail = '''<nav class="dm-nav-rail" aria-label="Lionex navigation">
    <a class="dm-nav-brand" href="/dashboard" aria-label="Lionex home" title="Lionex">L</a>
    <a class="dm-nav-link" href="/dashboard" aria-label="Home" title="Home">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m3 10 9-7 9 7v10a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1z"/></svg>
    </a>
    <a class="dm-nav-link is-active" href="{{ url_for('chat_home') }}" aria-label="Messages" title="Messages">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M21 11.5a8.5 8.5 0 0 1-12.8 7.3L3 20l1.3-4.3A8.5 8.5 0 1 1 21 11.5Z"/></svg>
    </a>
    <a class="dm-nav-link" href="/add-story" aria-label="Create story" title="Create story">
        <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 8v8M8 12h8"/></svg>
    </a>
    <span class="dm-nav-spacer"></span>
    <a class="dm-nav-link dm-nav-bottom" href="/dashboard" aria-label="Back to Lionex" title="Back to Lionex">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h16M4 12h16M4 19h16"/></svg>
    </a>
</nav>

'''
    html = html.replace(sidebar_anchor, rail + sidebar_anchor, 1)

if 'class="dm-mobile-back"' not in html and 'class="mobile-chat-back"' not in html:
    header_anchor = '<header class="chat-header">'
    if header_anchor not in html:
        sys.exit("ERROR: Could not find chat header in chat.html; no files changed.")
    back = '''<a class="dm-mobile-back" href="{{ url_for('chat_home') }}" aria-label="Back to conversations" title="Back to conversations">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m15 18-6-6 6-6"/></svg>
    </a>

    '''
    html = html.replace(header_anchor, header_anchor + "\n    " + back, 1)

# Insert stories between search and the filters/DM rows, reusing the existing component.
if 'class="dm-story-strip"' not in html:
    filters_anchor = '<div class="chat-tabs" id="chat-filters">'
    if filters_anchor not in html:
        sys.exit("ERROR: Could not locate chat filters in chat.html; no files changed.")
    story_strip = '''<section class="dm-story-strip" aria-label="Stories">
    <div class="dm-story-strip-heading"><span>Stories</span><span>Updates from your people</span></div>
    {% include "components/story_row.html" %}
</section>
<div class="dm-messages-heading">
    <h2>Messages</h2>
    <span>{{ friends|length }} conversations</span>
</div>

'''
    html = html.replace(filters_anchor, story_strip + filters_anchor, 1)

# Prefer real latest-message time over generic last-seen text on inbox rows.
if "last_message_time_display" not in html:
    time_pattern = re.compile(
        r'<div class="friend-time">\s*{% if f\.last_seen=="today" %}.*?{% endif %}\s*</div>',
        re.S,
    )
    replacement = '''<div class="friend-time">
    {% if f.last_message_time_display %}
        {{ f.last_message_time_display }}
    {% elif f.last_seen=="today" %}
        Now
    {% elif f.last_seen=="yesterday" %}
        Yesterday
    {% else %}
        {{ f.last_seen }}
    {% endif %}
</div>'''
    html, time_n = time_pattern.subn(replacement, html, count=1)
    if time_n != 1:
        sys.exit('ERROR: Could not safely replace the friend timestamp block; no files changed.')

# Persistent replies: reuse an existing composer preview if the project already has one.
if 'addAction("Reply"' not in html:
    copy_action = '    addAction("Copy", () => copyLionexMessage(message));'
    if copy_action not in html:
        sys.exit("ERROR: Could not find the existing Copy message action; no files changed.")
    html = html.replace(copy_action, '    addAction("Reply", () => startLionexReply(message));\n' + copy_action, 1)

if 'message.reply_to_id && message.reply_to_content' not in html:
    render_anchor = '    if (message.message_type === "call") {'
    if render_anchor not in html:
        sys.exit("ERROR: Could not locate renderMessage() insertion point for reply quotes; no files changed.")
    reply_quote = r'''    if (message.reply_to_id && message.reply_to_content) {
        const replyQuote = document.createElement("div");
        replyQuote.className = "message-reply-quote";
        const replyLabel = document.createElement("span");
        replyLabel.className = "message-reply-quote-label";
        replyLabel.textContent = message.reply_to_sender === {{ session["user"]|tojson }} ? "Reply to yourself" : `Reply to ${message.reply_to_sender || "message"}`;
        const replyText = document.createElement("span");
        replyText.className = "message-reply-quote-text";
        replyText.textContent = String(message.reply_to_content).startsWith("__LIONEX_ATTACHMENT__:") ? "Shared attachment" : String(message.reply_to_content);
        replyQuote.append(replyLabel, replyText);
        content.appendChild(replyQuote);
    }

'''
    html = html.replace(render_anchor, reply_quote + render_anchor, 1)

if 'reply_to_id: window.lionexReplyTarget' not in html:
    payload_pattern = re.compile(
        r'(body:\s*JSON\.stringify\(\{\s*to\s*:\s*user2\s*,\s*message\s*:\s*message)(\s*\}\))',
        re.S,
    )
    html, payload_n = payload_pattern.subn(
        r'\1,\n                reply_to_id: window.lionexReplyTarget ? Number(window.lionexReplyTarget.id) : null\2',
        html,
        count=1,
    )
    if payload_n != 1:
        sys.exit("ERROR: Could not safely add reply_to_id to sendMsg() payload; no files changed.")

if not re.search(r'input\.value\s*=\s*["\']{2}\s*;\s*(?:if\s*\(typeof clearLionexReply|clearLionexReply\()', html):
    send_clear_pattern = re.compile(r'input\.value\s*=\s*["\']{2}\s*;\s*stopTyping\(\);')
    html, clear_n = send_clear_pattern.subn(
        'input.value="";\n        if (typeof clearLionexReply === "function") clearLionexReply();\n        stopTyping();',
        html,
        count=1,
    )
    if clear_n != 1:
        sys.exit("ERROR: Could not safely locate send-success cleanup to reset reply state; no files changed.")

if 'id="lionex-reply-preview"' not in html:
    message_bar_anchor = '            <div class="message-bar">'
    if message_bar_anchor not in html:
        sys.exit("ERROR: Could not locate composer to add a reply preview; no files changed.")
    preview_markup = '''<div id="lionex-reply-preview" class="lionex-reply-preview" hidden>
                <div class="lionex-reply-preview-copy">
                    <span id="lionex-reply-label" class="lionex-reply-label">Replying</span>
                    <span id="lionex-reply-text" class="lionex-reply-text"></span>
                </div>
                <button type="button" id="lionex-reply-cancel" class="lionex-reply-cancel" aria-label="Cancel reply" title="Cancel reply">×</button>
            </div>

'''
    html = html.replace(message_bar_anchor, preview_markup + message_bar_anchor, 1)

if 'function startLionexReply(message)' not in html and 'window.startLionexReply' not in html:
    reply_helpers = r'''<script>
/* Lionex reply state and composer preview */
(function () {
    const replyPreview = document.getElementById("lionex-reply-preview");
    const replyLabel = document.getElementById("lionex-reply-label");
    const replyText = document.getElementById("lionex-reply-text");
    const replyCancel = document.getElementById("lionex-reply-cancel");
    const currentUser = {{ session["user"]|tojson }};

    window.lionexReplyTarget = null;
    window.startLionexReply = function (message) {
        if (!message || !message.id || message.message_type === "call") return;
        window.lionexReplyTarget = { id: Number(message.id), sender: String(message.sender || ""), content: String(message.content || "") };
        if (replyLabel) replyLabel.textContent = message.sender === currentUser ? "Replying to yourself" : "Replying to " + String(message.sender || "message");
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
        sys.exit(f"ERROR: Expected one </body> tag to place reply helpers; found {html.count('</body>')}. No files changed.")
    html = html.replace("</body>", reply_helpers + "\n</body>", 1)

# Reply persistence in PostgreSQL: lazy schema migration, same-conversation validation,
# and the minimal reply metadata needed by the renderer.
if "def ensure_lionex_reply_schema(conn):" not in run:
    reply_schema = '''# One-time per-process migration for persistent DM replies.
_lionex_reply_schema_ready = False

def ensure_lionex_reply_schema(conn):
    global _lionex_reply_schema_ready
    if _lionex_reply_schema_ready:
        return
    conn.execute("ALTER TABLE messages ADD COLUMN IF NOT EXISTS reply_to_id BIGINT REFERENCES messages(id) ON DELETE SET NULL")
    conn.commit()
    _lionex_reply_schema_ready = True


'''
    route_anchor = '@app.route("/api/messages/<user2>")'
    if route_anchor not in run:
        sys.exit("ERROR: Could not find GET messages route for reply schema migration; no files changed.")
    run = run.replace(route_anchor, reply_schema + route_anchor, 1)

get_start = run.find('@app.route("/api/messages/<user2>")')
get_end = run.find('@app.route("/api/messages/<int:message_id>/delete"', get_start)
if get_start < 0 or get_end < 0:
    sys.exit("ERROR: Could not identify the full GET messages route for reply changes; no files changed.")
get_chunk = run[get_start:get_end]
if "ensure_lionex_reply_schema(conn)" not in get_chunk:
    get_conn_anchor = '    conn = db()\n\n    u1, u2 = sorted([me, user2])'
    if get_conn_anchor not in get_chunk:
        sys.exit("ERROR: Could not safely initialize reply schema in GET messages route; no files changed.")
    get_chunk = get_chunk.replace(
        get_conn_anchor,
        '    conn = db()\n    ensure_lionex_reply_schema(conn)\n\n    u1, u2 = sorted([me, user2])',
        1,
    )
if "reply_to_sender" not in get_chunk:
    select_anchor = '            deleted_for_everyone\n        FROM messages\n        WHERE'
    select_replacement = '''            deleted_for_everyone,
            reply_to_id,
            (SELECT r.sender FROM messages r WHERE r.id = messages.reply_to_id) AS reply_to_sender,
            (SELECT r.content FROM messages r WHERE r.id = messages.reply_to_id) AS reply_to_content,
            (SELECT r.deleted_for_everyone FROM messages r WHERE r.id = messages.reply_to_id) AS reply_to_deleted_for_everyone
        FROM messages
        WHERE'''
    if select_anchor not in get_chunk:
        sys.exit("ERROR: Could not add reply fields to messages SELECT; no files changed.")
    get_chunk = get_chunk.replace(select_anchor, select_replacement, 1)
if 'msg.get("reply_to_id")' not in get_chunk:
    if get_chunk.count('        messages.append(msg)') != 1:
        sys.exit("ERROR: Could not uniquely locate messages.append(msg) to decrypt reply quote; no files changed.")
    get_chunk = get_chunk.replace(
        '        messages.append(msg)',
        '''        if msg.get("reply_to_id"):
            if msg.get("reply_to_deleted_for_everyone"):
                msg["reply_to_content"] = "This message was deleted"
            elif msg.get("reply_to_content"):
                try:
                    msg["reply_to_content"] = decrypt_text(msg["reply_to_content"])
                except Exception:
                    msg["reply_to_content"] = "Message unavailable"
        messages.append(msg)''',
        1,
    )
run = run[:get_start] + get_chunk + run[get_end:]

send_start = run.find('@app.route("/api/send-message", methods=["POST"])')
if send_start < 0:
    sys.exit("ERROR: Could not find /api/send-message route for reply persistence; no files changed.")
send_end_match = re.search(r'(?m)^@app\.route\s*\(', run[send_start + 1:])
send_end = send_start + 1 + send_end_match.start() if send_end_match else len(run)
send_chunk = run[send_start:send_end]
if "raw_reply_to_id" not in send_chunk:
    content_anchor = '    content = data.get("message", "").strip()\n\n    if not receiver or not content:'
    content_replacement = '''    content = data.get("message", "").strip()
    raw_reply_to_id = data.get("reply_to_id")
    if raw_reply_to_id in (None, ""):
        reply_to_id = None
    else:
        try:
            if isinstance(raw_reply_to_id, bool):
                raise ValueError
            reply_to_id = int(raw_reply_to_id)
            if reply_to_id <= 0:
                raise ValueError
        except (TypeError, ValueError):
            return {"error": "invalid reply target"}, 400

    if not receiver or not content:'''
    if content_anchor not in send_chunk:
        sys.exit("ERROR: Could not safely parse reply target in /api/send-message; no files changed.")
    send_chunk = send_chunk.replace(content_anchor, content_replacement, 1)
if "ensure_lionex_reply_schema(conn)" not in send_chunk:
    send_conn_anchor = '    conn = db()\n\n    try:\n        u1, u2 = sorted([sender, receiver])'
    if send_conn_anchor not in send_chunk:
        sys.exit("ERROR: Could not initialize reply schema in /api/send-message; no files changed.")
    send_chunk = send_chunk.replace(
        send_conn_anchor,
        '    conn = db()\n    ensure_lionex_reply_schema(conn)\n\n    try:\n        u1, u2 = sorted([sender, receiver])',
        1,
    )
if "reply target is not in this conversation" not in send_chunk:
    validation_anchor = '        # Get the real Lionex user ID for AI memory.'
    validation_replacement = '''        if reply_to_id is not None:
            reply_row = conn.execute("""
                SELECT id FROM messages
                WHERE id = %s
                  AND ((sender = %s AND receiver = %s)
                    OR (sender = %s AND receiver = %s))
            """, (reply_to_id, sender, receiver, receiver, sender)).fetchone()
            if not reply_row:
                return {"error": "reply target is not in this conversation"}, 400

        # Get the real Lionex user ID for AI memory.'''
    if validation_anchor not in send_chunk:
        sys.exit("ERROR: Could not insert reply-target conversation validation; no files changed.")
    send_chunk = send_chunk.replace(validation_anchor, validation_replacement, 1)
if "reply_to_id" not in send_chunk[send_chunk.find('INSERT INTO messages'):send_chunk.find('#  AI CITIZEN REPLY') if '#  AI CITIZEN REPLY' in send_chunk else len(send_chunk)]:
    insert_old = '''        conn.execute("""
            INSERT INTO messages
            (
                sender,
                receiver,
                content
            )
            VALUES (%s, %s, %s)
        """, (
            sender,
            receiver,
            encrypted_content
        ))'''
    insert_new = '''        conn.execute("""
            INSERT INTO messages
            (
                sender,
                receiver,
                content,
                reply_to_id
            )
            VALUES (%s, %s, %s, %s)
        """, (
            sender,
            receiver,
            encrypted_content,
            reply_to_id
        ))'''
    if insert_old not in send_chunk:
        sys.exit("ERROR: Could not safely update the message INSERT for replies; no files changed.")
    send_chunk = send_chunk.replace(insert_old, insert_new, 1)
run = run[:send_start] + send_chunk + run[send_end:]

# Add a deliberate empty state for the desktop inbox if the main `{% if user2 %}` has no else.
main_pos = html.find('<main class="chat-section">')
outer_if_pos = html.find('{% if user2 %}', main_pos)
if main_pos < 0 or outer_if_pos < 0:
    sys.exit("ERROR: Could not find main chat section and its user2 condition; no files changed.")
endif_start, endif_end, has_outer_else = matching_outer_endif(html, outer_if_pos)
if not has_outer_else:
    empty_state = '''{% else %}
<section class="dm-empty-state" aria-label="No conversation selected">
    <div class="dm-empty-mark" aria-hidden="true">
        <svg viewBox="0 0 64 64"><circle cx="32" cy="32" r="27"/><path d="m18 25 28-9-9 28-5-12z"/><path d="m32 32 14-16"/></svg>
    </div>
    <h2>Your messages</h2>
    <p>Pick a conversation to continue, or find someone new on Lionex.</p>
    <a href="/dashboard" class="dm-empty-cta">Explore Lionex</a>
</section>
'''
    html = html[:endif_start] + empty_state + html[endif_start:]

# --- Premium desktop + responsive mobile inbox CSS ---------------------------
css_marker = "/* ===== LIONEX DM INBOX REFRESH ===== */"
if css_marker not in css:
    css += r'''

/* ===== LIONEX DM INBOX REFRESH ===== */
.dm-nav-rail {
    display: flex;
    flex: 0 0 70px;
    width: 70px;
    min-width: 70px;
    height: 100%;
    flex-direction: column;
    align-items: center;
    gap: 12px;
    padding: 18px 0 16px;
    background: #09090d;
    border-right: 1px solid rgba(255,255,255,.075);
    z-index: 30;
}
.dm-nav-brand, .dm-nav-link {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 44px;
    height: 44px;
    flex: 0 0 44px;
    color: #dedde8;
    border-radius: 15px;
    text-decoration: none;
    transition: background 150ms ease, color 150ms ease, transform 150ms ease;
}
.dm-nav-brand {
    margin-bottom: 18px;
    color: #fff;
    border: 1px solid rgba(139,115,255,.42);
    background: linear-gradient(145deg, rgba(128,101,255,.22), rgba(255,255,255,.04));
    font-size: 21px;
    font-weight: 800;
    letter-spacing: -1px;
}
.dm-nav-link svg { width: 23px; height: 23px; fill: none; stroke: currentColor; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }
.dm-nav-link:hover, .dm-nav-link.is-active { color: #fff; background: rgba(128,101,255,.17); }
.dm-nav-link:hover { transform: translateY(-1px); }
.dm-nav-spacer { flex: 1 1 auto; }
.dm-nav-bottom { margin-top: auto; }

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
.lionex-reply-preview-copy { display: flex; flex-direction: column; gap: 3px; min-width: 0; }
.lionex-reply-label, .message-reply-quote-label { color: #b8aaff; font-size: 12px; font-weight: 650; }
.lionex-reply-text { display: block; overflow: hidden; color: #e9e7f2; font-size: 13px; line-height: 1.35; text-overflow: ellipsis; white-space: nowrap; max-width: min(70vw, 620px); }
.lionex-reply-cancel { flex: 0 0 30px; width: 30px; height: 30px; border: 0; border-radius: 50%; background: rgba(255,255,255,.08); color: #e7e3f5; font-size: 22px; line-height: 1; cursor: pointer; }
.message-reply-quote { display: flex; flex-direction: column; gap: 3px; margin: 0 0 8px; padding: 7px 9px; border-left: 3px solid #a18cff; border-radius: 7px; background: rgba(0,0,0,.20); max-width: 100%; text-align: left; }
.message-reply-quote-text { color: rgba(255,255,255,.84); font-size: 12px; line-height: 1.35; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; overflow-wrap: anywhere; }

@media (min-width: 769px) {
    .app { min-width: 0; }
    .sidebar {
        flex: 0 0 390px;
        width: 390px;
        min-width: 350px;
        max-width: 430px;
        background: #0b0b10;
        border-right: 1px solid rgba(255,255,255,.075);
    }
    .chat-section { min-width: 0; flex: 1 1 auto; }
    .dm-story-strip {
        display: block;
        padding: 14px 16px 13px;
        border-bottom: 1px solid rgba(255,255,255,.065);
        overflow: hidden;
    }
    .dm-story-strip-heading, .dm-messages-heading {
        display: flex;
        align-items: baseline;
        justify-content: space-between;
        gap: 12px;
    }
    .dm-story-strip-heading { margin-bottom: 12px; color: #f5f4fb; font-size: 13px; font-weight: 650; }
    .dm-story-strip-heading span + span { color: #777783; font-size: 11px; font-weight: 400; }
    .dm-story-strip .story-row {
        display: flex;
        flex-wrap: nowrap;
        gap: 13px;
        max-width: 100%;
        overflow-x: auto;
        overflow-y: hidden;
        padding: 2px 1px 5px;
        scrollbar-width: none;
    }
    .dm-story-strip .story-row::-webkit-scrollbar { display: none; }
    .dm-story-strip .story-item-wrapper,
    .dm-story-strip .story-story-link {
        display: flex;
        flex: 0 0 66px;
        width: 66px;
        min-width: 0;
        flex-direction: column;
        align-items: center;
        gap: 6px;
        color: #dedde8;
        text-decoration: none;
        text-align: center;
        font-size: 11px;
    }
    .dm-story-strip .story-ring {
        display: grid;
        place-items: center;
        width: 58px;
        height: 58px;
        flex: 0 0 58px;
        padding: 3px;
        border-radius: 50%;
    }
    .dm-story-strip .story-unviewed { background: linear-gradient(135deg, #7c5cff, #ee3d91, #ffb34f); }
    .dm-story-strip .story-viewed { background: #42424c; }
    .dm-story-strip .user-story { border: 1px dashed #706b82; background: #17171e; }
    .dm-story-strip .story-avatar {
        display: grid;
        place-items: center;
        width: 100%;
        height: 100%;
        overflow: hidden;
        border: 2px solid #0b0b10;
        border-radius: 50%;
        background: #1c1b25;
        color: white;
    }
    .dm-story-strip .story-avatar-img { width: 100%; height: 100%; object-fit: cover; border-radius: 50%; }
    .dm-story-strip .story-avatar-letter { font-size: 18px; font-weight: 700; }
    .dm-story-strip .story-story-link > span,
    .dm-story-strip .story-item-wrapper > a > span {
        display: block;
        width: 100%;
        overflow: hidden;
        color: #d5d3df;
        text-overflow: ellipsis;
        white-space: nowrap;
    }
    .dm-messages-heading { padding: 16px 18px 10px; }
    .dm-messages-heading h2 { margin: 0; color: #f5f4fb; font-size: 17px; font-weight: 720; letter-spacing: -.25px; }
    .dm-messages-heading span { color: #7d7c89; font-size: 11px; }
    .friends-list { min-height: 0; }
    .friend-card { position: relative; min-height: 77px; border-radius: 15px; }
    .friend-avatar { flex: 0 0 54px; width: 54px; height: 54px; border-radius: 50%; overflow: hidden; }
    .friend-avatar img { width: 100%; height: 100%; object-fit: cover; }
    .friend-content { min-width: 0; }
    .friend-name { color: #f3f2f8; font-size: 13px; font-weight: 650; }
    .friend-time { color: #858491; font-size: 11px; white-space: nowrap; }
    .friend-preview { display: -webkit-box; -webkit-line-clamp: 1; -webkit-box-orient: vertical; overflow: hidden; color: #9d9ba9; font-size: 12px; line-height: 1.4; }
    .dm-empty-state {
        display: flex;
        flex: 1 1 auto;
        min-width: 0;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 32px;
        text-align: center;
        background: radial-gradient(ellipse at 50% 45%, rgba(128,101,255,.055), transparent 55%), #09090d;
    }
    .dm-empty-mark { display: grid; place-items: center; width: 88px; height: 88px; margin-bottom: 22px; border: 1px solid rgba(255,255,255,.8); border-radius: 50%; }
    .dm-empty-mark svg { width: 55px; height: 55px; fill: none; stroke: #f7f5ff; stroke-width: 1.5; stroke-linecap: round; stroke-linejoin: round; }
    .dm-empty-state h2 { margin: 0 0 8px; color: #f7f6fb; font-size: 21px; font-weight: 600; }
    .dm-empty-state p { max-width: 330px; margin: 0 0 20px; color: #9a99a7; font-size: 14px; line-height: 1.6; }
    .dm-empty-cta { padding: 10px 16px; border-radius: 11px; background: #8065ff; color: white; text-decoration: none; font-size: 13px; font-weight: 650; }
    .dm-empty-cta:hover { background: #927cff; }
    .dm-mobile-back { display: none; }
}

@media (max-width: 768px) {
    .dm-nav-rail { display: none !important; }
    .app.has-inbox-only { display: flex; width: 100%; height: 100dvh; min-height: 0; }
    .app.has-inbox-only .sidebar {
        display: flex !important;
        width: 100%; min-width: 0; max-width: none; height: 100%;
        flex: 1 1 100%; border-right: 0;
    }
    .app.has-inbox-only .chat-section { display: none !important; }
    .app.has-open-chat .sidebar { display: none !important; }
    .app.has-open-chat .chat-section { display: flex !important; width: 100%; min-width: 0; }
    .app.has-open-chat.mobile-dm-list > .sidebar {
        display: flex !important;
        position: fixed !important;
        inset: 0 !important;
        z-index: 9999 !important;
        width: 100vw !important;
        min-width: 0 !important;
        max-width: 100vw !important;
        height: 100dvh !important;
        border: 0 !important;
    }
    .app.has-open-chat.mobile-dm-list > .chat-section { display: none !important; }
    .app.has-open-chat .chat-header { display: flex; gap: 10px; padding-left: 10px; }
    .dm-mobile-back {
        display: inline-flex;
        flex: 0 0 40px;
        align-items: center;
        justify-content: center;
        width: 40px;
        height: 42px;
        color: #f4f2ff;
        border-radius: 13px;
        text-decoration: none;
        -webkit-tap-highlight-color: transparent;
    }
    .dm-mobile-back svg { width: 25px; height: 25px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
    .dm-mobile-back:active { background: rgba(255,255,255,.08); }
    .dm-story-strip { display: block; padding: 12px 14px 11px; border-bottom: 1px solid rgba(255,255,255,.065); overflow: hidden; }
    .dm-story-strip-heading, .dm-messages-heading { display: flex; align-items: baseline; justify-content: space-between; gap: 10px; }
    .dm-story-strip-heading { margin-bottom: 10px; color: #f5f4fb; font-size: 13px; font-weight: 650; }
    .dm-story-strip-heading span + span { color: #777783; font-size: 10px; font-weight: 400; }
    .dm-story-strip .story-row { display: flex; flex-wrap: nowrap; gap: 11px; max-width: 100%; overflow-x: auto; overflow-y: hidden; padding: 2px 1px 5px; scrollbar-width: none; }
    .dm-story-strip .story-row::-webkit-scrollbar { display: none; }
    .dm-story-strip .story-item-wrapper, .dm-story-strip .story-story-link { display: flex; flex: 0 0 62px; width: 62px; min-width: 0; flex-direction: column; align-items: center; gap: 5px; color: #dedde8; text-decoration: none; text-align: center; font-size: 10px; }
    .dm-story-strip .story-ring { display: grid; place-items: center; width: 54px; height: 54px; flex: 0 0 54px; padding: 3px; border-radius: 50%; }
    .dm-story-strip .story-unviewed { background: linear-gradient(135deg, #7c5cff, #ee3d91, #ffb34f); }
    .dm-story-strip .story-viewed { background: #42424c; }
    .dm-story-strip .user-story { border: 1px dashed #706b82; background: #17171e; }
    .dm-story-strip .story-avatar { display: grid; place-items: center; width: 100%; height: 100%; overflow: hidden; border: 2px solid #0b0b10; border-radius: 50%; background: #1c1b25; color: white; }
    .dm-story-strip .story-avatar-img { width: 100%; height: 100%; object-fit: cover; border-radius: 50%; }
    .dm-story-strip .story-story-link > span, .dm-story-strip .story-item-wrapper > a > span { display: block; width: 100%; overflow: hidden; color: #d5d3df; text-overflow: ellipsis; white-space: nowrap; }
    .dm-messages-heading { padding: 13px 16px 8px; }
    .dm-messages-heading h2 { margin: 0; color: #f5f4fb; font-size: 16px; font-weight: 720; }
    .dm-messages-heading span { color: #7d7c89; font-size: 10px; }
}
'''

# Write backups only after all target patterns have been validated and transformations succeeded.
timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
for path, old_content in originals.items():
    backup = path.with_name(path.name + f".bak-inbox-refresh-{timestamp}")
    shutil.copy2(path, backup)

RUN_PATH.write_text(run, encoding="utf-8")
HTML_PATH.write_text(html, encoding="utf-8")
CSS_PATH.write_text(css, encoding="utf-8")
print("Lionex inbox refresh applied.")
print("- Added desktop navigation rail and a premium inbox empty state.")
print("- Added a responsive story strip using components/story_row.html and existing story routes.")
print("- Mobile /chat now shows the inbox; selecting a conversation shows the chat; back arrow returns to /chat.")
print("- DM rows now use the latest stored message preview and its timestamp, including common attachment labels.")
print("- Added persistent Reply references, quoted-message rendering, and same-conversation validation.")
print("Timestamped backups were created for run.py, templates/chat.html, and static/css/chat.css.")
print("Next checks: python -m py_compile run.py && git diff --check")

