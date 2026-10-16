from flask import request, session
from flask_socketio import emit
from uuid import UUID
from utils.database import get_db

from services.call_log_service import (
    create_call_log,
    accept_call_for_receiver,
    reject_call_for_receiver,
    finish_call_for_participant,
)

users = {}
sid_to_user = {}


def broadcast_presence(socketio):
    socketio.emit(
        "presence-update",
        {
            "online_users": list(users.keys())
        }
    )



def authenticated_socket_user():
    """Return the username bound to this authenticated socket."""
    username = sid_to_user.get(request.sid)
    if not username or session.get("user") != username:
        return None
    return username


def fetch_call_record(call_id):
    """Fetch authoritative call participants and state from PostgreSQL."""
    with get_db() as conn:
        return conn.execute(
            """
            SELECT call_id, caller, receiver, status, accepted_at, ended_at
            FROM call_logs
            WHERE call_id = %s
            """,
            (str(call_id),),
        ).fetchone()


def touch_user_last_seen(username):
    """Persist activity for a registered, authenticated socket user."""
    try:
        with get_db() as conn:
            result = conn.execute("""
                UPDATE users
                SET last_seen = CURRENT_TIMESTAMP::text
                WHERE username = %s
            """, (username,))
            if result.rowcount == 0:
                print("[PRESENCE] No user row updated for:", username)
    except Exception as exc:
        # Presence persistence must not crash Socket.IO event handling.
        print("[PRESENCE] Could not save last_seen:", exc)


def register_call_events(socketio):

    # 
    # CONNECT
    # 

    @socketio.on("connect")
    def handle_connect():
        # Socket connections must belong to an authenticated Flask session.
        if not session.get("user"):
            print("[CALL] Rejecting unauthenticated socket")
            return False

        print(f"\n CONNECT : {request.sid}")

    # 
    # DISCONNECT
    # 

    @socketio.on("disconnect")
    def handle_disconnect():

        sid = request.sid

        username = sid_to_user.pop(sid, None)

        if not username:
            print("\n========== DISCONNECT ==========")
            print("Username : None")
            print("Socket   :", sid)
            print("Ignoring unregistered socket")
            print("================================")
            return

        touch_user_last_seen(username)

        if users.get(username) == sid:
            del users[username]

        print("\n========== DISCONNECT ==========")
        print("Username :", username)
        print("Socket   :", sid)
        print("Online   :", list(users.keys()))
        print("================================")

        broadcast_presence(socketio)

    # 
    # REGISTER
    # 

    @socketio.on("register")
    def register(data):
        # Identity comes from the authenticated server-side session.
        username = session.get("user")

        if not username or not isinstance(data, dict):
            return False

        requested_username = data.get("username")

        # Reject attempts to register this socket as a different account.
        if requested_username != username:
            emit("registration-error", {
                "error": "identity_mismatch"
            })
            return False

        old_sid = users.get(username)

        if old_sid and old_sid != request.sid:
            sid_to_user.pop(old_sid, None)

        users[username] = request.sid
        sid_to_user[request.sid] = username

        touch_user_last_seen(username)

        print("\n========== REGISTER ==========")
        print("Username :", username)
        print("Socket   :", request.sid)
        print("Users    :", list(users.keys()))
        print("==============================")

        broadcast_presence(socketio)

    # 
    # CALL USER
    # 

    @socketio.on("call-user")
    def call_user(data):
        caller = authenticated_socket_user()
        if not caller or not isinstance(data, dict):
            return

        receiver = data.get("to")
        offer = data.get("offer")
        call_id = data.get("call_id")
        if not isinstance(receiver, str) or receiver == caller or offer is None:
            return
        try:
            UUID(str(call_id))
        except (ValueError, TypeError, AttributeError):
            return

        if users.get(caller) != request.sid:
            return
        if receiver not in users:
            emit("user-offline", {"user": receiver}, room=request.sid)
            return

        try:
            create_call_log(
                call_id=str(call_id),
                caller=caller,
                receiver=receiver,
                call_type="voice",
            )
        except Exception:
            print("[CALL] Could not create call log")
            return

        socketio.emit(
            "incoming-call",
            {
                "from": caller,
                "offer": offer,
                "avatar": data.get("avatar", ""),
                "call_id": str(call_id),
            },
            room=users[receiver],
        )

    @socketio.on("accept-call")
    def accept_call(data):
        username = authenticated_socket_user()
        if not username or not isinstance(data, dict):
            return

        call_id = data.get("call_id")
        answer = data.get("answer")
        if answer is None:
            return
        try:
            UUID(str(call_id))
        except (ValueError, TypeError, AttributeError):
            return

        try:
            row = accept_call_for_receiver(str(call_id), username)
        except Exception:
            print("[CALL ACCEPT] Database operation failed")
            return
        if not row:
            return

        caller = row["caller"]
        caller_sid = users.get(caller)
        if caller_sid:
            socketio.emit(
                "call-accepted",
                {"answer": answer, "call_id": str(call_id)},
                room=caller_sid,
            )

    @socketio.on("reject-call")
    def reject_call(data):
        username = authenticated_socket_user()
        if not username or not isinstance(data, dict):
            return

        call_id = data.get("call_id")
        try:
            UUID(str(call_id))
        except (ValueError, TypeError, AttributeError):
            return

        try:
            row = reject_call_for_receiver(str(call_id), username)
        except Exception:
            print("[CALL REJECT] Database operation failed")
            return
        if not row:
            return

        caller_sid = users.get(row["caller"])
        if caller_sid:
            socketio.emit(
                "call-rejected", {"call_id": str(call_id)}, room=caller_sid
            )

    @socketio.on("ice-candidate")
    def ice_candidate(data):
        username = authenticated_socket_user()
        if not username or not isinstance(data, dict):
            return

        call_id = data.get("call_id")
        candidate = data.get("candidate")
        if candidate is None:
            return
        try:
            UUID(str(call_id))
        except (ValueError, TypeError, AttributeError):
            return

        try:
            call = fetch_call_record(str(call_id))
        except Exception:
            print("[CALL ICE] Database lookup failed")
            return
        if not call or call["status"] != "accepted" or call["ended_at"] is not None:
            return

        if username == call["caller"]:
            receiver = call["receiver"]
        elif username == call["receiver"]:
            receiver = call["caller"]
        else:
            return

        receiver_sid = users.get(receiver)
        if receiver_sid:
            socketio.emit(
                "ice-candidate",
                {"candidate": candidate, "call_id": str(call_id)},
                room=receiver_sid,
            )

    @socketio.on("end-call")
    def end_call(data):
        username = authenticated_socket_user()
        if not username or not isinstance(data, dict):
            return

        call_id = data.get("call_id")
        reason = data.get("reason", "ended")
        if reason not in {"ended", "no_answer"}:
            reason = "ended"
        try:
            UUID(str(call_id))
        except (ValueError, TypeError, AttributeError):
            return

        try:
            row = finish_call_for_participant(
                str(call_id), username, reason
            )
        except Exception:
            print("[CALL END] Database operation failed")
            return
        if not row:
            return

        other = row["receiver"] if username == row["caller"] else row["caller"]
        other_sid = users.get(other)
        if other_sid:
            socketio.emit(
                "call-ended", {"call_id": str(call_id)}, room=other_sid
            )
