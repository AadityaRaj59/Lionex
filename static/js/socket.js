window.socket = io({

    transports: ["websocket", "polling"],

    reconnection: true,

    reconnectionAttempts: Infinity,

    reconnectionDelay: 1000

});

window.socket.on("connect", () => {

    console.log("🟢 Connected:", window.socket.id);

    if (window.currentUser) {

        window.socket.emit("register", {

            username: window.currentUser

        });

    }

});

window.socket.on("disconnect", () => {

    console.log("🔴 Disconnected");

});

window.socket.on("reconnect", () => {

    console.log("🟢 Reconnected");

    if (window.currentUser) {

        window.socket.emit("register", {

            username: window.currentUser

        });

    }

});
