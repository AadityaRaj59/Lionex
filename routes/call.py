from flask import request
from flask_socketio import emit

users = {}


def register_call_events(socketio):

    # =====================================================
    # SOCKET CONNECT
    # =====================================================

    @socketio.on("connect")
    def connect():

        print(f"[SOCKET CONNECT] {request.sid}")

    # =====================================================
    # SOCKET DISCONNECT
    # =====================================================

    @socketio.on("disconnect")
    def disconnect():

        sid = request.sid

        username = None

        for user, user_sid in list(users.items()):

            if user_sid == sid:

                username = user

                del users[user]

                break

        print(f"[SOCKET DISCONNECT] {username}")
        print("[ONLINE USERS]", list(users.keys()))

    # =====================================================
    # REGISTER USER
    # =====================================================

    @socketio.on("register")
    def register(data):

        username = data.get("username")

        if not username:
            return

        if username in users:

            print(f"[REGISTER] Updating socket for {username}")

        users[username] = request.sid

        print("\n========== REGISTER ==========")
        print("Username :", username)
        print("Socket   :", request.sid)
        print("Online   :", list(users.keys()))
        print("==============================")

    # =====================================================
    # OUTGOING CALL
    # =====================================================

    @socketio.on("call-user")
    def call_user(data):

        caller = data.get("from")
        receiver = data.get("to")
        offer = data.get("offer")
        avatar = data.get("avatar", "")

        print("\n========== CALL REQUEST ==========")
        print("Caller   :", caller)
        print("Receiver :", receiver)
        print("Online   :", list(users.keys()))
        print("==================================")

        if receiver not in users:

            print(f"[CALL] {receiver} is OFFLINE")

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

        print(f"[CALL] Incoming call sent to {receiver}")

    # =====================================================
    # ACCEPT CALL
    # =====================================================

    @socketio.on("accept-call")
    def accept_call(data):

        caller = data.get("to")
        answer = data.get("answer")

        print(f"[CALL ACCEPTED] -> {caller}")

        if caller not in users:

            print("[CALL] Caller not online")

            return

        socketio.emit(
            "call-accepted",
            {
                "answer": answer
            },
            room=users[caller]
        )

    # =====================================================
    # REJECT CALL
    # =====================================================

    @socketio.on("reject-call")
    def reject_call(data):

        caller = data.get("to")

        print(f"[CALL REJECTED] -> {caller}")

        if caller not in users:
            return

        socketio.emit(
            "call-rejected",
            {},
            room=users[caller]
        )

    # =====================================================
    # ICE CANDIDATES
    # =====================================================

    @socketio.on("ice-candidate")
    def ice_candidate(data):

        receiver = data.get("to")
        candidate = data.get("candidate")

        print(f"[ICE] Forwarding candidate -> {receiver}")

        if receiver not in users:

            print("[ICE] Receiver not online")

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

        receiver = data.get("to")

        print(f"[CALL ENDED] -> {receiver}")

        if receiver not in users:
            return

        socketio.emit(
            "call-ended",
            {},
            room=users[receiver]
        )
