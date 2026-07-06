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

        "📥 SOCKET:",

        event,

        args

    );

});

const originalEmit = callSocket.emit.bind(callSocket);

callSocket.emit = function (event, data) {

    console.log(

        "📤 EMIT:",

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

    peerConnection = new RTCPeerConnection(

        rtcConfig

    );

    window.peerConnection = peerConnection;

    localStream.getTracks().forEach(track => {

        peerConnection.addTrack(

            track,

            localStream

        );

    });

    peerConnection.ontrack = (event) => {

        remoteStream = event.streams[0];

        let audio = document.getElementById(

            "remote-audio"

        );

        if (!audio) {

            audio = document.createElement(

                "audio"

            );

            audio.id = "remote-audio";

            audio.autoplay = true;

            document.body.appendChild(

                audio

            );

        }

        audio.srcObject = remoteStream;

    };

    peerConnection.onicecandidate = (event) => {

        if (!event.candidate) {

            return;

        }

        callSocket.emit(

            "ice-candidate",

            {

                to: window.getCurrentCaller(),

                candidate: event.candidate

            }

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

    // Prevent multiple calls
    if (window.isCallInProgress()) {

        console.log("Call already in progress.");

        return;

    }

    // Determine receiver
    const receiver = username || window.chatUser;

    if (!receiver) {

        console.error("No user selected for calling.");

        return;

    }

    // Determine avatar
    const receiverAvatar = avatar || window.chatAvatar || "";

    // Save globally
    window.chatUser = receiver;
    window.chatAvatar = receiverAvatar;

    window.setCurrentCaller(receiver);

    console.log("========== OUTGOING CALL ==========");

    console.log("Caller   :", window.currentUser);

    console.log("Receiver :", receiver);

    console.log("Avatar   :", receiverAvatar);

    console.log("Socket   :", callSocket.id);

    console.log("===================================");

    // Open Call UI
    window.openCall(

        receiver,

        receiverAvatar

    );

    try {

        await startVoice();

        if (!peerConnection) {

            throw new Error(

                "Peer connection was not created."

            );

        }

        window.setCallInProgress(true);

        window.callStatus.textContent = "Calling...";

        window.startRingingTimeout();

        const offer = await peerConnection.createOffer({

            offerToReceiveAudio: true,

            offerToReceiveVideo: false

        });

        await peerConnection.setLocalDescription(

            offer

        );

        callSocket.emit(

            "call-user",

            {

                from: window.currentUser,

                to: receiver,

                offer: offer,

                avatar: receiverAvatar

            }

        );

        console.log("📤 CALL EMIT COMPLETE");

    }

    catch (error) {

        console.error(

            "Voice Call Error:",

            error

        );

        window.callStatus.textContent =

            "Call Failed";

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

                    answer: answer

                }

            );

            while (pendingCandidates.length) {

                const candidate =

                    pendingCandidates.shift();

                await peerConnection.addIceCandidate(

                    new RTCIceCandidate(candidate)

                );

            }

            console.log("✅ Call Accepted");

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

            console.log("✅ Connected");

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

            ? "🔇"

            : "🎤";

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

            ? "🔊"

            : "🔈";

    };

}


window.startVoice = startVoice;
window.createPeerConnection = createPeerConnection;

console.log("✅ call.js loaded");
