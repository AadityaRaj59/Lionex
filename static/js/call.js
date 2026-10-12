const callSocket = window.socket;

if (!callSocket) {

    throw new Error(

        "window.socket is undefined. Check script loading order."

    );

}

/* =========================================================
   DEBUG
========================================================= */

callSocket.onAny((event, ...args) => {

    console.log(

        " SOCKET:",

        event,

        args

    );

});

const originalEmit = callSocket.emit.bind(callSocket);

callSocket.emit = function (event, data) {

    console.log(

        " EMIT:",

        event,

        data

    );

    return originalEmit(

        event,

        data

    );

};
/* =========================================================
   WEBRTC VARIABLES
========================================================= */

let localStream = null;

let peerConnection = null;

let remoteStream = null;

let pendingCandidates = [];

let muted = false;

let speakerEnabled = true;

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
   MICROPHONE
========================================================= */

async function startVoice() {

    try {

        localStream = await navigator.mediaDevices.getUserMedia({

            audio: true,

            video: false

        });

        window.localStream = localStream;

        if (window.callStatus) {

            window.callStatus.textContent = "Microphone Ready";

        }

        await createPeerConnection();

    }

    catch (err) {

        console.error(err);

        alert("Microphone permission denied.");

        window.closeCall();

    }

}

/* =========================================================
   PEER CONNECTION
========================================================= */

async function createPeerConnection() {

    if (peerConnection) {

        peerConnection.close();
        peerConnection = null;

    }

    if (!window.localStream) {

        throw new Error("Local stream not available.");

    }

    localStream = window.localStream;

    peerConnection = new RTCPeerConnection(rtcConfig);

    window.peerConnection = peerConnection;

    console.log(" Adding local tracks...");

    localStream.getTracks().forEach(track => {

        console.log(" Track:", track.kind, track.label);

        peerConnection.addTrack(track, localStream);

    });

    /* ==========================================
       REMOTE AUDIO
    ========================================== */

    peerConnection.ontrack = async (event) => {

        console.log(" Remote track received");

        remoteStream = event.streams[0];

        let audio = document.getElementById("remote-audio");

        if (!audio) {

            audio = document.createElement("audio");

            audio.id = "remote-audio";
            audio.autoplay = true;
            audio.playsInline = true;

            document.body.appendChild(audio);

        }

        audio.srcObject = remoteStream;

        try {

            await audio.play();

            console.log(" Remote audio playing");

        }

        catch (err) {

            console.error(" Audio play failed:", err);

        }

    };

    /* ==========================================
       ICE CANDIDATES
    ========================================== */

    peerConnection.onicecandidate = (event) => {

        if (!event.candidate) return;

        console.log(" Sending ICE:", event.candidate.type);

        callSocket.emit("ice-candidate", {
            to: window.getCurrentCaller(),
            call_id: window.callId,
            candidate: event.candidate
        });

    };

    /* ==========================================
       CONNECTION DEBUG
    ========================================== */

    peerConnection.onconnectionstatechange = () => {

        console.log(
            " Connection State:",
            peerConnection.connectionState
        );

    };

    peerConnection.oniceconnectionstatechange = () => {

        console.log(
            " ICE State:",
            peerConnection.iceConnectionState
        );

    };

    peerConnection.onsignalingstatechange = () => {

        console.log(
            " Signaling State:",
            peerConnection.signalingState
        );

    };

    registerPeerEvents();

}

/* =========================================================
   OUTGOING CALL
========================================================= */

/* =========================================================
   OUTGOING CALL (GLOBAL)
========================================================= */

async function callUser(username = null, avatar = null) {

    if (window.isCallInProgress()) {

        console.log(" Call already in progress.");

        return;

    }

    const receiver = username || window.chatUser;

    if (!receiver) {

        console.error(" No receiver selected.");

        return;

    }

    const receiverAvatar = avatar || window.chatAvatar || "";

    window.chatUser = receiver;
    window.chatAvatar = receiverAvatar;
    window.setCurrentCaller(receiver);

    console.log("========== OUTGOING CALL ==========");
    console.log("Caller      :", window.currentUser);
    console.log("Receiver    :", receiver);
    console.log("Avatar      :", receiverAvatar);
    console.log("Socket ID   :", callSocket.id);
    console.log("===================================");

    window.openCall(receiver, receiverAvatar);

    try {

        await startVoice();

        if (!peerConnection) {

            throw new Error("PeerConnection was not created.");

        }

        if (!localStream) {

            throw new Error("Local stream is missing.");

        }

        console.log(" Local Tracks:");

        localStream.getTracks().forEach(track => {

            console.log(
                track.kind,
                track.enabled,
                track.readyState,
                track.label
            );

        });

        window.setCallInProgress(true);

        window.callStatus.textContent = "Calling...";

        window.startRingingTimeout();

        console.log(" Creating Offer...");

        const offer = await peerConnection.createOffer({

            offerToReceiveAudio: true,
            offerToReceiveVideo: false

        });

        console.log(" Offer Created");

        await peerConnection.setLocalDescription(offer);

        console.log(" Local Description Set");

        const callId = crypto.randomUUID();
        window.callId = callId;

        callSocket.emit("call-user", {

            from: window.currentUser,
            to: receiver,
            offer: peerConnection.localDescription,
            avatar: receiverAvatar,
            call_id: callId

        });

        console.log(" Call request sent.");

    }

    catch (error) {

        console.error(" Voice Call Error:", error);

        window.callStatus.textContent = "Call Failed";

        window.setCallInProgress(false);

        window.closeCall();

    }

}

// Global function
window.callUser = callUser;


/* =========================================================
   CALL BUTTON
========================================================= */

window.callUser = callUser;



/* =========================================================
   ACCEPT CALL
========================================================= */

if (window.acceptBtn) {

    window.acceptBtn.onclick = async () => {

        try {

            window.incomingControls.style.display = "none";

            window.activeControls.style.display = "flex";

            window.callStatus.textContent = "Connecting...";

            await startVoice();

            if (!peerConnection) {

                throw new Error("Peer connection not created.");

            }

            if (!window.pendingOffer) {

                throw new Error("No incoming offer.");

            }

            await peerConnection.setRemoteDescription(

                new RTCSessionDescription(

                    window.pendingOffer

                )

            );

            const answer =

                await peerConnection.createAnswer();

            await peerConnection.setLocalDescription(

                answer

            );

            window.stopRingingTimeout();

            callSocket.emit(

                "accept-call",

                {

                    to: window.getCurrentCaller(),
                    answer: answer,
                    call_id: window.callId

                }

            );

            while (pendingCandidates.length) {

                const candidate =

                    pendingCandidates.shift();

                await peerConnection.addIceCandidate(

                    new RTCIceCandidate(candidate)

                );

            }

            console.log(" Call Accepted");

        }

        catch (err) {

            console.error(err);

            window.callStatus.textContent =

                "Connection Failed";

            setTimeout(

                window.closeCall,

                1500

            );

        }

    };

}



/* =========================================================
   CALL ACCEPTED
========================================================= */

callSocket.on(

    "call-accepted",

    async (data) => {

        if (!data || !data.call_id || data.call_id !== window.callId) return;

        try {

            window.stopRingingTimeout();

            if (!peerConnection) return;

            await peerConnection.setRemoteDescription(

                new RTCSessionDescription(

                    data.answer

                )

            );

            window.callStatus.textContent =

                "Connected";

            window.startTimer();

            console.log(" Connected");

        }

        catch (err) {

            console.error(err);

            window.callStatus.textContent =

                "Connection Failed";

            setTimeout(

                window.closeCall,

                1500

            );

        }

    }

);


/* =========================================================
   ICE CANDIDATES
========================================================= */

callSocket.on("ice-candidate", async (data) => {

    if (!data.candidate) return;
    if (!data.call_id || data.call_id !== window.callId) return;

    if (

        !peerConnection ||

        !peerConnection.remoteDescription ||

        !peerConnection.remoteDescription.type

    ) {

        pendingCandidates.push(

            data.candidate

        );

        return;

    }

    try {

        await peerConnection.addIceCandidate(

            new RTCIceCandidate(

                data.candidate

            )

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

                window.callStatus.textContent =

                    "Connecting...";

                break;

            case "connected":

                window.callStatus.textContent =

                    "Connected";

                window.startTimer();

                break;

            case "disconnected":

                window.callStatus.textContent =

                    "Disconnected";

                setTimeout(

                    window.closeCall,

                    1000

                );

                break;

            case "failed":

                window.callStatus.textContent =

                    "Connection Failed";

                setTimeout(

                    window.closeCall,

                    1500

                );

                break;

            case "closed":

                window.closeCall();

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
   MUTE
========================================================= */

if (window.muteBtn) {

    window.muteBtn.onclick = () => {

        if (!localStream) return;

        muted = !muted;

        localStream.getAudioTracks().forEach(track => {

            track.enabled = !muted;

        });

        window.muteBtn.classList.toggle(

            "active",

            muted

        );

        window.muteBtn.textContent =

            muted

            ? ""

            : "";

    };

}

/* =========================================================
   SPEAKER
========================================================= */

if (window.speakerBtn) {

    window.speakerBtn.onclick = () => {

        const audio =

            document.getElementById(

                "remote-audio"

            );

        if (!audio) return;

        speakerEnabled = !speakerEnabled;

        audio.muted = !speakerEnabled;

        window.speakerBtn.classList.toggle(

            "active",

            !speakerEnabled

        );

        window.speakerBtn.textContent =

            speakerEnabled

            ? ""

            : "";

    };

}


window.startVoice = startVoice;
window.createPeerConnection = createPeerConnection;

console.log(" call.js loaded");
