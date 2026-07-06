from flask import request
from flask_socketio import emit

users = {}


def register_call_events(socketio):

    # ======================================================
    # REGISTER
    # ======================================================

    @socketio.on("register")
    def register(data):

        username = data.get("username")

        if not username:
            return

        users[username] = request.sid

        print(f"[CALL] {username} connected")
        print("[ONLINE USERS]", list(users.keys()))

    # ======================================================
    # DISCONNECT
    # ======================================================

    @socketio.on("disconnect")
    def disconnect():

        sid = request.sid

        for username, user_sid in list(users.items()):

            if user_sid == sid:

                del users[username]

                print(f"[CALL] {username} disconnected")
                print("[ONLINE USERS]", list(users.keys()))

                break

    # ======================================================
    # CALL USER
    # ======================================================

    @socketio.on("call-user")
    def call_user(data):

        caller = data.get("from")
        receiver = data.get("to")
        offer = data.get("offer")
        avatar = data.get("avatar", "")

        print("\n========== CALL REQUEST ==========")
        print("Caller   :", caller)
        print("Receiver :", receiver)
        print("Socket ID:", request.sid)
        print("Online   :", list(users.keys()))
        print("==================================")

        if receiver not in users:

            print(f"[CALL] {receiver} is OFFLINE")

            emit(
                "user-offline",
                room=request.sid
            )

            return

        print(f"[CALL] Forwarding call to {receiver}")

        emit(
            "incoming-call",
            {
                "from": caller,
                "offer": offer,
                "avatar": avatar
            },
            room=users[receiver]
        )

        print(f"[CALL] Incoming call emitted to {receiver}")

    # ======================================================
    # ACCEPT CALL
    # ======================================================

    @socketio.on("accept-call")
    def accept_call(data):

        receiver = data.get("to")
        answer = data.get("answer")

        print(f"[CALL] Accepted -> {receiver}")

        if receiver not in users:

            print("[CALL] Caller disconnected")

            return

        emit(
            "call-accepted",
            {
                "answer": answer
            },
            room=users[receiver]
        )

    # ======================================================
    # REJECT CALL
    # ======================================================

    @socketio.on("reject-call")
    def reject_call(data):

        receiver = data.get("to")

        print(f"[CALL] Rejected -> {receiver}")

        if receiver not in users:

            return

        emit(
            "call-rejected",
            room=users[receiver]
        )

    # ======================================================
    # ICE CANDIDATES
    # ======================================================

    @socketio.on("ice-candidate")
    def ice_candidate(data):

        receiver = data.get("to")
        candidate = data.get("candidate")

        if receiver not in users:

            return

        emit(
            "ice-candidate",
            {
                "candidate": candidate
            },
            room=users[receiver]
        )

    # ======================================================
    # END CALL
    # ======================================================

    @socketio.on("end-call")
    def end_call(data):

        receiver = data.get("to")

        print(f"[CALL] Ended -> {receiver}")

        if receiver not in users:

            return

        emit(
            "call-ended",
            room=users[receiver]
        )
