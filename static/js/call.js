const socket = window.socket;

socket.onAny((event, ...args) => {

    console.log(
        "📥 SOCKET EVENT:",
        event,
        args
    );

});

socket.emit = ((originalEmit) => {

    return function (event, data) {

        console.log(
            "📤 EMIT:",
            event,
            data
        );

        return originalEmit.call(
            socket,
            event,
            data
        );

    };

})(socket.emit);


/* =========================================================
   VARIABLES
========================================================= */

let localStream = null;
let peerConnection = null;
let remoteStream = null;
let callTimer = null;
let seconds = 0;
let currentCaller = null;
let pendingCandidates = [];
let callInProgress = false;

const rtcConfig = {

    iceServers: [

        {
            urls: [
                "stun:stun.l.google.com:19302"
            ]
        }

    ]

};

/* =========================================================
   UI
========================================================= */

const callModal = document.getElementById("call-modal");

const callName = document.getElementById("call-name");

const callStatus = document.getElementById("call-status");

const callTime = document.getElementById("call-time");

const callAvatar = document.getElementById("call-avatar");

const incomingControls =
document.getElementById("incoming-controls");

const activeControls =
document.getElementById("active-controls");

const acceptBtn =
document.getElementById("accept-call-btn");

const declineBtn =
document.getElementById("decline-call-btn");

const muteBtn =
document.getElementById("mute-btn");

const speakerBtn =
document.getElementById("speaker-btn");

const endBtn =
document.getElementById("end-call-btn");

/* =========================================================
   SOCKET
========================================================= */

socket.on("connect", () => {

    console.log("Connected:", socket.id);

    socket.emit(
        "register",
        {
            username: window.currentUser
        }
    );

    console.log(
        "REGISTER SENT:",
        window.currentUser
    );

});

/* =========================================================
   OPEN CALL WINDOW
========================================================= */

function openCall(name, avatar) {

    currentCaller = name;

    seconds = 0;

    callName.textContent = name;

    callStatus.textContent = "Calling...";

    callTime.textContent = "00:00";

    /* ==========================================
       AVATAR
    ========================================== */

    if (avatar && avatar.trim() !== "") {

        callAvatar.src = avatar;

    } else {

        callAvatar.src =
            `/static/uploads/${name}/posts/${name}_profile.png`;

    }

    callAvatar.onerror = () => {

        callAvatar.onerror = null;

        callAvatar.src =
            "/static/images/lionex_favicon.png";

    };

    /* ==========================================
       RESET CONTROLS
    ========================================== */

    if (incomingControls) {

        incomingControls.style.display = "none";

    }

    if (activeControls) {

        activeControls.style.display = "flex";

    }

    /* ==========================================
       RESET TIMER
    ========================================== */

    clearInterval(callTimer);

    callTime.textContent = "00:00";

    /* ==========================================
       SHOW MODAL
    ========================================== */

    if (callModal) {

        callModal.classList.remove("hidden");

    }

    console.log("Call UI opened for:", name);

}

/* =========================================================
   CLOSE CALL
========================================================= */

function closeCall() {

    clearInterval(callTimer);

    clearTimeout(ringingTimeout);

    if (localStream) {

        localStream.getTracks().forEach(track => track.stop());

        localStream = null;

    }

    if (peerConnection) {

        peerConnection.close();

        peerConnection = null;

    }

    resetCallState();

    if (callModal) {

        callModal.classList.add("hidden");

    }

    if (incomingControls) {

        incomingControls.style.display = "none";

    }

    if (activeControls) {

        activeControls.style.display = "none";

    }

    const audio = document.getElementById("remote-audio");

    if (audio) {

        audio.pause();

        audio.srcObject = null;

        audio.remove();

    }

}


/* =========================================================
   TIMER
========================================================= */

function startTimer() {

    clearInterval(callTimer);

    seconds = 0;

    callTimer = setInterval(() => {

        seconds++;

        const mins = String(Math.floor(seconds / 60)).padStart(2, "0");

        const secs = String(seconds % 60).padStart(2, "0");

        callTime.textContent = `${mins}:${secs}`;

    }, 1000);

}


/* =========================================================
   MICROPHONE
========================================================= */

async function startVoice() {

    try {

        localStream = await navigator.mediaDevices.getUserMedia({

            audio: true,

            video: false

        });

        callStatus.textContent = "Microphone Ready";

        await createPeerConnection();

    }

    catch (err) {

        console.error(err);

        alert("Microphone permission denied.");

        closeCall();

    }

}


/* =========================================================
   PEER CONNECTION
========================================================= */

async function createPeerConnection() {

    peerConnection = new RTCPeerConnection(rtcConfig);

    localStream.getTracks().forEach(track => {

        peerConnection.addTrack(track, localStream);

    });

    peerConnection.ontrack = (event) => {

        remoteStream = event.streams[0];

        let audio = document.getElementById("remote-audio");

        if (!audio) {

            audio = document.createElement("audio");

            audio.id = "remote-audio";

            audio.autoplay = true;

            document.body.appendChild(audio);

        }

        audio.srcObject = remoteStream;

    };

    peerConnection.onicecandidate = (event) => {

        if (!event.candidate) return;

        socket.emit("ice-candidate", {

            to: currentCaller || window.chatUser,

            candidate: event.candidate

        });

    };

    registerPeerEvents();

}


/* =========================================================
   OUTGOING CALL
========================================================= */

async function callUser() {

    if (!window.chatUser) {

        console.error("No chat user selected.");

        return;

    }

    if (callInProgress) {

        console.log("Call already in progress.");

        return;

    }

    currentCaller = window.chatUser;

    console.log("========== OUTGOING CALL ==========");
    console.log("Caller   :", window.currentUser);
    console.log("Receiver :", currentCaller);
    console.log("Avatar   :", window.chatAvatar);
    console.log("Socket   :", socket.id);
    console.log("===================================");

    openCall(

        currentCaller,

        window.chatAvatar

    );

    if (incomingControls) {

        incomingControls.style.display = "none";

    }

    if (activeControls) {

        activeControls.style.display = "flex";

    }

    try {

        await startVoice();

        if (!peerConnection) {

            throw new Error("Peer connection was not created.");

        }

        callInProgress = true;

        callStatus.textContent = "Calling...";

        startRingingTimeout();

        const offer = await peerConnection.createOffer({

            offerToReceiveAudio: true,

            offerToReceiveVideo: false

        });

        await peerConnection.setLocalDescription(

            offer

        );

        socket.emit(

            "call-user",

            {

                from: window.currentUser,

                to: currentCaller,

                offer: offer,

                avatar: window.chatAvatar

            }

        );

        console.log("📤 CALL EMIT COMPLETE");

        console.log({

            from: window.currentUser,

            to: currentCaller,

            socket: socket.id

        });

    }

    catch (error) {

        console.error("Voice Call Error:", error);

        callStatus.textContent = "Call Failed";

        callInProgress = false;

        closeCall();

    }

}



/* =========================================================
   CALL BUTTON
========================================================= */

window.callUser = callUser;

/* =========================================================
   OUTGOING CALL STATUS
========================================================= */

socket.on(

    "user-offline",

    () => {

        callStatus.textContent =

            "User Offline";

        setTimeout(

            closeCall,

            1500

        );

    }

);

socket.on(

    "call-rejected",

    () => {

        callStatus.textContent =

            "Call Declined";

        setTimeout(

            closeCall,

            1500

        );

    }

);

socket.on(

    "call-ended",

    () => {

        callStatus.textContent =

            "Call Ended";

        setTimeout(

            closeCall,

            1000

        );

    }

);


/* =========================================================
   END CALL BUTTON
========================================================= */

if (endBtn) {

    endBtn.onclick = () => {

        console.log("========== END CALL ==========");
        console.log("Caller :", window.currentUser);
        console.log("Receiver :", currentCaller || window.chatUser);
        console.log("Socket :", socket.id);
        console.log("==============================");

        if (

            socket &&

            socket.connected &&

            (currentCaller || window.chatUser)

        ) {

            socket.emit(

                "end-call",

                {

                    to: currentCaller || window.chatUser

                }

            );

            console.log("📤 END CALL EMITTED");

        } else {

            console.warn(

                "Unable to emit end-call.",

                {

                    connected: socket.connected,

                    receiver: currentCaller || window.chatUser

                }

            );

        }

        callStatus.textContent = "Call Ended";

        callInProgress = false;

        stopRingingTimeout();

        setTimeout(() => {

            closeCall();

        }, 300);

    };

}
/* =========================================================
   INCOMING CALL
========================================================= */

socket.on("incoming-call", async (data) => {

    currentCaller = data.from;

    callName.textContent = data.from;

    callStatus.textContent = "Incoming Call";

    callTime.textContent = "00:00";

    seconds = 0;

    if (data.avatar && data.avatar.trim() !== "") {

        callAvatar.src = data.avatar;

    } else {

        callAvatar.src =
        `/static/uploads/${data.from}/posts/${data.from}_profile.png`;

    }

    callAvatar.onerror = () => {

        callAvatar.onerror = null;

        callAvatar.src =
        "/static/images/lionex_favicon.png";

    };

    if (callModal) {

        callModal.classList.remove("hidden");

    }

    if (incomingControls) {

        incomingControls.style.display = "flex";

    }

    if (activeControls) {

        activeControls.style.display = "none";

    }

    window.pendingOffer = data.offer;

    console.log("Incoming call from:", data.from);

});

/* =========================================================
   ACCEPT CALL
========================================================= */

if (acceptBtn) {

    acceptBtn.onclick = async () => {

        try {

            incomingControls.style.display = "none";

            activeControls.style.display = "flex";

            callStatus.textContent = "Connecting...";

            await startVoice();

            if (!peerConnection) {

                throw new Error("Peer connection not created.");

            }

            if (!window.pendingOffer) {

                throw new Error("No incoming offer found.");

            }

            await peerConnection.setRemoteDescription(

                new RTCSessionDescription(

                    window.pendingOffer

                )

            );

            const answer = await peerConnection.createAnswer();

            await peerConnection.setLocalDescription(

                answer

            );

            stopRingingTimeout();

            socket.emit(

                "accept-call",

                {

                    to: currentCaller,

                    answer: answer

                }

            );

            while (pendingCandidates.length) {

                const candidate = pendingCandidates.shift();

                try {

                    await peerConnection.addIceCandidate(

                        new RTCIceCandidate(candidate)

                    );

                }

                catch (err) {

                    console.error(

                        "ICE Candidate Error:",

                        err

                    );

                }

            }

            console.log("Call accepted.");

        }

        catch (err) {

            console.error(

                "Accept Call Error:",

                err

            );

            callStatus.textContent = "Connection Failed";

            setTimeout(

                closeCall,

                1500

            );

        }

    };

}

/* =========================================================
   DECLINE CALL
========================================================= */

if (declineBtn) {

    declineBtn.onclick = () => {

        socket.emit(

            "reject-call",

            {

                to: currentCaller

            }

        );

        closeCall();

    };

}


/* =========================================================
   CALL ACCEPTED
========================================================= */

socket.on(

    "call-accepted",

    async (data) => {

        try {

            stopRingingTimeout();

            if (!peerConnection) {

                console.error("Peer connection not found.");

                return;

            }

            await peerConnection.setRemoteDescription(

                new RTCSessionDescription(

                    data.answer

                )

            );

            callStatus.textContent = "Connected";

            startTimer();

            console.log("Call connected.");

        }

        catch (err) {

            console.error(

                "Failed to establish call:",

                err

            );

            callStatus.textContent = "Connection Failed";

            setTimeout(

                closeCall,

                1500

            );

        }

    }

);


/* =========================================================
   ICE CANDIDATES
========================================================= */

socket.on("ice-candidate", async (data) => {

    if (!data.candidate) return;

    if (

        !peerConnection ||

        !peerConnection.remoteDescription ||

        !peerConnection.remoteDescription.type

    ) {

        pendingCandidates.push(data.candidate);

        return;

    }

    try {

        await peerConnection.addIceCandidate(

            new RTCIceCandidate(data.candidate)

        );

    }

    catch (err) {

        console.error(

            "ICE Error:",

            err

        );

    }

});


/* =========================================================
   CONNECTION STATE
========================================================= */

function registerPeerEvents() {

    if (!peerConnection) return;

    peerConnection.onconnectionstatechange = () => {

        const state = 

            peerConnection.connectionState;

        console.log(

            "Connection:",

            state

        );

        switch (state) {

            case "connecting":

                callStatus.textContent =

                    "Connecting...";

                break;

            case "connected":

                callStatus.textContent =

                    "Connected";

                startTimer();

                break;

            case "disconnected":

                callStatus.textContent =

                    "Disconnected";

                setTimeout(

                    closeCall,

                    1000

                );

                break;

            case "failed":

                callStatus.textContent =

                    "Connection Failed";

                setTimeout(

                    closeCall,

                    1500

                );

                break;

            case "closed":

                closeCall();

                break;

        }

    };

    peerConnection.oniceconnectionstatechange = () => {

        console.log(

            "ICE:",

            peerConnection.iceConnectionState

        );

    };

}


/* =========================================================
   UPDATE CREATEPEERCONNECTION
========================================================= */

/*
At the END of createPeerConnection()

add:

registerPeerEvents();

Do NOT create another peer connection.
Just call this function after
peerConnection has been created.
*/

/* =========================================================
   MUTE
========================================================= */

let muted = false;

if (muteBtn) {

    muteBtn.onclick = () => {

        if (!localStream) return;

        muted = !muted;

        localStream.getAudioTracks().forEach(track => {

            track.enabled = !muted;

        });

        muteBtn.classList.toggle("active", muted);

        muteBtn.textContent =

            muted ? "🔇" : "🎤";

    };

}


/* =========================================================
   SPEAKER
========================================================= */

let speakerEnabled = true;

if (speakerBtn) {

    speakerBtn.onclick = () => {

        const audio =

            document.getElementById(

                "remote-audio"

            );

        if (!audio) return;

        speakerEnabled = !speakerEnabled;

        audio.muted = !speakerEnabled;

        speakerBtn.classList.toggle(

            "active",

            !speakerEnabled

        );

        speakerBtn.textContent =

            speakerEnabled

            ? "🔊"

            : "🔈";

    };

}


/* =========================================================
   CALL TIMEOUT
========================================================= */

let ringingTimeout = null;

function startRingingTimeout() {

    clearTimeout(ringingTimeout);

    ringingTimeout = setTimeout(() => {

        if (

            peerConnection &&

            peerConnection.connectionState !== "connected"

        ) {

            callStatus.textContent =

                "No Answer";

            socket.emit(

                "end-call",

                {

                    to: currentCaller ||

                        window.chatUser

                }

            );

            setTimeout(

                closeCall,

                1500

            );

        }

    }, 30000);

}

function stopRingingTimeout() {

    clearTimeout(ringingTimeout);

}


/* =========================================================
   UPDATE TIMER
========================================================= */

const oldStartTimer = startTimer;

startTimer = function () {

    stopRingingTimeout();

    oldStartTimer();

};


/* =========================================================
   COMPLETE CLEANUP
========================================================= */

function resetCallState() {

    clearInterval(callTimer);

    clearTimeout(ringingTimeout);

    seconds = 0;

    pendingCandidates = [];

    currentCaller = null;

    callInProgress = false;

    window.pendingOffer = null;

    muted = false;

    speakerEnabled = true;

    if (muteBtn) {

        muteBtn.classList.remove("active");

        muteBtn.textContent = "🎤";

    }

    if (speakerBtn) {

        speakerBtn.classList.remove("active");

        speakerBtn.textContent = "🔊";

    }

    callTime.textContent = "00:00";

    callStatus.textContent = "Calling...";

}



/* =========================================================
   PAGE CLOSE
========================================================= */

window.addEventListener(

    "beforeunload",

    () => {

        socket.emit(

            "end-call",

            {

                to: currentCaller ||

                    window.chatUser

            }

        );

        if (peerConnection) {

            peerConnection.close();

        }

        if (localStream) {

            localStream.getTracks().forEach(

                track => track.stop()

            );

        }

    }

);

console.log("✅ call.js loaded");
