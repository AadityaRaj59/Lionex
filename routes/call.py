from flask import request
from flask_socketio import emit
from uuid import UUID

from services.call_log_service import (
    create_call_log,
    mark_call_accepted,
    mark_call_rejected,
    mark_call_ended,
    mark_call_missed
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


def register_call_events(socketio):

    # =====================================================
    # CONNECT
    # =====================================================

    @socketio.on("connect")
    def handle_connect():

        print(f"\n🟢 CONNECT : {request.sid}")

    # =====================================================
    # DISCONNECT
    # =====================================================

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

        if users.get(username) == sid:
            del users[username]

        print("\n========== DISCONNECT ==========")
        print("Username :", username)
        print("Socket   :", sid)
        print("Online   :", list(users.keys()))
        print("================================")

        broadcast_presence(socketio)

    # =====================================================
    # REGISTER
    # =====================================================

    @socketio.on("register")
    def register(data):

        if not isinstance(data, dict):
            return

        username = data.get("username")

        if not username:
            return

        old_sid = users.get(username)

        if old_sid:
            sid_to_user.pop(old_sid, None)

        users[username] = request.sid
        sid_to_user[request.sid] = username

        print("\n========== REGISTER ==========")
        print("Username :", username)
        print("Socket   :", request.sid)
        print("Users    :", users)
        print("==============================")

        broadcast_presence(socketio)

    # =====================================================
    # CALL USER
    # =====================================================

    @socketio.on("call-user")
    def call_user(data):

        if not isinstance(data, dict):
            return

        caller = data.get("from")
        receiver = data.get("to")
        offer = data.get("offer")
        avatar = data.get("avatar", "")

        if not caller or not receiver or offer is None:
            print("[CALL] Invalid payload")
            return

        print("\n========== CALL ==========")
        print("Caller   :", caller)
        print("Receiver :", receiver)
        print("Users    :", users)
        print("==========================")

        if receiver not in users:

            print(f"[CALL] {receiver} OFFLINE")

            emit(
                "user-offline",
                {
                    "user": receiver
                },
                room=request.sid
            )

            return

        socketio.emit(
            "incoming-call",
            {
                "from": caller,
                "offer": offer,
                "avatar": avatar
            },
            room=users[receiver]
        )

        print(f"[CALL] Incoming call delivered -> {receiver}")

    # =====================================================
    # ACCEPT CALL
    # =====================================================

    @socketio.on("accept-call")
    def accept_call(data):

        if not isinstance(data, dict):
            return

        caller = data.get("to")
        answer = data.get("answer")

        if not caller or answer is None:
            return

        if caller not in users:

            print(f"[CALL ACCEPT] {caller} offline")

            return

        socketio.emit(
            "call-accepted",
            {
                "answer": answer
            },
            room=users[caller]
        )

        print(f"[CALL ACCEPTED] {caller}")

    # =====================================================
    # REJECT CALL
    # =====================================================

    @socketio.on("reject-call")
    def reject_call(data):

        if not isinstance(data, dict):
            return

        caller = data.get("to")

        if not caller:
            return

        if caller not in users:
            return

        socketio.emit(
            "call-rejected",
            {},
            room=users[caller]
        )

        print(f"[CALL REJECTED] {caller}")

    # =====================================================
    # ICE CANDIDATE
    # =====================================================

    @socketio.on("ice-candidate")
    def ice_candidate(data):

        if not isinstance(data, dict):
            return

        receiver = data.get("to")
        candidate = data.get("candidate")

        if not receiver or candidate is None:
            return

        if receiver not in users:

            print("\n========== ICE ==========")
            print("Receiver :", receiver)
            print("Users    :", users)
            print("=========================")

            return

        socketio.emit(
            "ice-candidate",
            {
                "candidate": candidate
            },
            room=users[receiver]
        )

    # =====================================================
    # END CALL
    # =====================================================

    @socketio.on("end-call")
    def end_call(data):

        if not isinstance(data, dict):
            return

        receiver = data.get("to")

        if not receiver:
            return

        if receiver not in users:
            return

        socketio.emit(
            "call-ended",
            {},
            room=users[receiver]
        )

        print(f"[CALL ENDED] {receiver}")
