console.log(" socket.js loaded");

if (typeof io === "undefined") {

    console.error(" Socket.IO library not loaded.");

} else {

    window.socket = io(window.location.origin, {

        transports: ["websocket", "polling"],
        reconnection: true,
        reconnectionAttempts: Infinity,
        reconnectionDelay: 1000

    });

    /* ==========================================
       CONNECT
    ========================================== */

    window.socket.on("connect", () => {

        console.log(" Connected:", window.socket.id);

        if (window.currentUser) {

            window.socket.emit("register", {

                username: window.currentUser

            });

            console.log(" Registered:", window.currentUser);

        }

    });

    /* ==========================================
       RECONNECTED
    ========================================== */

    window.socket.on("reconnect", () => {

        console.log(" Reconnected");

        if (window.currentUser) {

            window.socket.emit("register", {

                username: window.currentUser

            });

        }

    });

    /* ==========================================
       PRESENCE UPDATE
    ========================================== */

    window.socket.on("presence-update", (data) => {

        console.log(" Presence Update:", data.online_users);

        console.log("Current Chat User:", window.chatUser);

        const onlineUsers = data.online_users || [];

        /* ---------- Chat Header ---------- */

        const chatStatus = document.getElementById("chat-status");

        if (chatStatus && window.chatUser) {

            if (onlineUsers.includes(window.chatUser)) {
                chatStatus.textContent = "Online";
                chatStatus.dataset.online = "true";
            } else {
                chatStatus.dataset.online = "false";
                // Keep the server-rendered last-seen text instead of
                // replacing it with "Offline" on every presence broadcast.
                if (chatStatus.textContent.trim() === "Online") {
                    chatStatus.textContent = "Last seen just now";
                }
            }

        }

        /* ---------- Sidebar ---------- */

        document.querySelectorAll(".friend-card").forEach(card => {

            const href = card.getAttribute("href") || "";

            const username = href.split("/").pop();

            const avatar = card.querySelector(".friend-avatar");

            let dot = avatar ? avatar.querySelector(".online-dot") : null;

            const online = onlineUsers.includes(username);

            if (online) {

                if (!dot && avatar) {

                    dot = document.createElement("span");

                    dot.className = "online-dot";

                    avatar.appendChild(dot);

                }

            } else {

                if (dot) {

                    dot.remove();

                }

            }

            const time = card.querySelector(".friend-time");

            if (time) {

                if (online) {
                    time.textContent = "Now";
                } else if (time.textContent.trim() === "Now") {
                    time.textContent = "Just now";
                }

            }

        });

    });

    /* ==========================================
       DISCONNECT
    ========================================== */

    window.socket.on("disconnect", (reason) => {

        console.log(" Disconnected:", reason);

    });

    /* ==========================================
       ERROR
    ========================================== */

    window.socket.on("connect_error", (err) => {

        console.error(" Connect Error:", err);

    });

}
