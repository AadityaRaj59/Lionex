console.log("socket.js loaded");

if (typeof io === "undefined") {

    console.error("Socket.IO library NOT loaded");

} else {

    window.socket = io(window.location.origin);

    window.socket.on("connect", () => {

        console.log("✅ Socket connected:", window.socket.id);

        window.socket.emit("register", {
            username: window.currentUser
        });

        console.log("✅ Register sent:", window.currentUser);

    });

    window.socket.on("disconnect", () => {

        console.log("❌ Socket disconnected");

    });

    window.socket.on("connect_error", (err) => {

        console.error("Socket connect error:", err);

    });

}
