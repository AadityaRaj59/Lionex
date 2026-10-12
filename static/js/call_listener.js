const socket = window.socket;

/* =========================================================
   VARIABLES
========================================================= */

let currentCaller = null;
let callTimer = null;
let seconds = 0;
let callInProgress = false;

let ringingTimeout = null;

/* =========================================================
   UI
========================================================= */

const callModal =
document.getElementById("call-modal");

const callName =
document.getElementById("call-name");

const callStatus =
document.getElementById("call-status");

const callTime =
document.getElementById("call-time");

const callAvatar =
document.getElementById("call-avatar");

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
   OPEN CALL
========================================================= */

function openCall(name, avatar) {

    currentCaller = name;

    seconds = 0;

    callName.textContent = name;

    callStatus.textContent = "Calling...";

    callTime.textContent = "00:00";

    if (avatar && avatar.trim() !== "") {

        callAvatar.src = avatar;

    }

    else {

        callAvatar.src =
        `/static/uploads/${name}/posts/${name}_profile.png`;

    }

    callAvatar.onerror = () => {

        callAvatar.onerror = null;

        callAvatar.src =
        "/static/images/lionex_favicon.png";

    };

    clearInterval(callTimer);

    if (incomingControls) {

        incomingControls.style.display = "none";

    }

    if (activeControls) {

        activeControls.style.display = "flex";

    }

    if (callModal) {

        callModal.classList.remove("hidden");

    }

}

/* =========================================================
   CLOSE CALL
========================================================= */

function closeCall() {

    clearInterval(callTimer);

    clearTimeout(ringingTimeout);

    if (callModal) {

        callModal.classList.add("hidden");

    }

    if (incomingControls) {

        incomingControls.style.display = "none";

    }

    if (activeControls) {

        activeControls.style.display = "none";

    }

    resetCallState();

}


/* =========================================================
   TIMEOUT
========================================================= */

function startRingingTimeout() {

    clearTimeout(ringingTimeout);

    ringingTimeout = setTimeout(() => {

        callStatus.textContent = "No Answer";

        socket.emit(

            "end-call",

            {

                to: currentCaller,
                call_id: window.callId,
                reason: "no_answer"

            }

        );

        setTimeout(

            closeCall,

            1500

        );

    }, 30000);

}

function stopRingingTimeout() {

    clearTimeout(ringingTimeout);

}

/* =========================================================
   TIMER
========================================================= */

function startTimer() {

    stopRingingTimeout();

    clearInterval(callTimer);

    seconds = 0;

    callTimer = setInterval(() => {

        seconds++;

        const mins = String(

            Math.floor(seconds / 60)

        ).padStart(2, "0");

        const secs = String(

            seconds % 60

        ).padStart(2, "0");

        callTime.textContent =

            `${mins}:${secs}`;

    }, 1000);

}


/* =========================================================
   RESET
========================================================= */

function resetCallState() {

    clearInterval(callTimer);

    clearTimeout(ringingTimeout);

    seconds = 0;

    currentCaller = null;

    callInProgress = false;

    window.pendingOffer = null;
    window.callId = null;

    if (window.localStream) {

        window.localStream.getTracks().forEach(track => {

            track.stop();

        });

    }

    window.localStream = null;

    if (window.peerConnection) {

        window.peerConnection.close();

    }

    window.peerConnection = null;

    const audio = document.getElementById(

        "remote-audio"

    );

    if (audio) {

        audio.srcObject = null;

    }

    if (muteBtn) {

        muteBtn.classList.remove("active");

        muteBtn.textContent = "";

    }

    if (speakerBtn) {

        speakerBtn.classList.remove("active");

        speakerBtn.textContent = "";

    }

    if (callStatus) {

        callStatus.textContent = "Calling...";

    }

    if (callTime) {

        callTime.textContent = "00:00";

    }

    if (callName) {

        callName.textContent = "";

    }

    if (callAvatar) {

        callAvatar.onerror = null;

        callAvatar.src = "/static/images/lionex_favicon.png";

    }

    if (incomingControls) {

        incomingControls.style.display = "none";

    }

    if (activeControls) {

        activeControls.style.display = "none";

    }

}

/* =========================================================
   INCOMING CALL
========================================================= */

socket.on("incoming-call", (data) => {

    window.callDirection = "incoming";

    currentCaller = data.from;

    openCall(

        data.from,

        data.avatar

    );

    callStatus.textContent = "Incoming Call";

    if (incomingControls) {

        incomingControls.style.display = "flex";

    }

    if (activeControls) {

        activeControls.style.display = "none";

    }

    window.pendingOffer = data.offer;
    window.callId = data.call_id;

    console.log("Incoming call:", data.from);

});

/* =========================================================
   PRESENCE
========================================================= */

socket.on("presence-update", (data) => {
    // Do not overwrite an incoming call with presence status.
    if (window.callDirection === "incoming") {
        return;
    }


    if (!currentCaller) return;

    const online = data.online_users || [];

    if (online.includes(currentCaller)) {

        if (
            callStatus &&
            callStatus.textContent === "User Offline"
        ) {

            callStatus.textContent = "Online";

        }

    } else {

        if (
            callStatus &&
            callStatus.textContent === "Online"
        ) {

            callStatus.textContent = "User Offline";

        }

    }

});

/* =========================================================
   USER OFFLINE
========================================================= */

socket.on("user-offline", (data) => {

    if (!currentCaller) return;

    // Ignore offline events while receiving an incoming call.
    if (window.callDirection === "incoming") {
        console.log("Ignoring user-offline during incoming call:", data);
        return;
    }

    // Only react to the current caller.
    if (data && data.user && data.user !== currentCaller) {
        return;
    }

    callStatus.textContent = "User Offline";

    setTimeout(

        closeCall,

        1500

    );

});

/* =========================================================
   CALL REJECTED
========================================================= */

socket.on("call-rejected", (data) => {

    if (!data || !data.call_id || data.call_id !== window.callId) return;

    callStatus.textContent = "Call Declined";

    setTimeout(

        closeCall,

        1500

    );

});

/* =========================================================
   CALL ENDED
========================================================= */

socket.on("call-ended", (data) => {

    if (!data || !data.call_id || data.call_id !== window.callId) return;

    callStatus.textContent = "Call Ended";

    setTimeout(

        closeCall,

        1000

    );

});

/* =========================================================
   END CALL
========================================================= */

if (endBtn) {

    endBtn.onclick = () => {

        if (

            socket.connected &&

            currentCaller

        ) {

            socket.emit(

                "end-call",

                {

                    to: currentCaller,
                    call_id: window.callId

                }

            );

        }

        callStatus.textContent = "Call Ended";

        setTimeout(

            closeCall,

            300

        );

    };

}

/* =========================================================
   DECLINE
========================================================= */

if (declineBtn) {

    declineBtn.onclick = () => {

        socket.emit(

            "reject-call",

            {

                to: currentCaller,
                call_id: window.callId

            }

        );

        closeCall();

    };

}



/* =========================================================
   GLOBAL HELPERS
========================================================= */

window.openCall = openCall;
window.closeCall = closeCall;
window.startTimer = startTimer;
window.startRingingTimeout = startRingingTimeout;
window.stopRingingTimeout = stopRingingTimeout;
window.resetCallState = resetCallState;
window.callModal = callModal;

window.callName = callName;

window.callStatus = callStatus;

window.callTime = callTime;

window.callAvatar = callAvatar;

window.incomingControls = incomingControls;

window.activeControls = activeControls;

window.acceptBtn = acceptBtn;

window.declineBtn = declineBtn;

window.muteBtn = muteBtn;

window.speakerBtn = speakerBtn;

window.endBtn = endBtn;
/* =========================================================
   GLOBAL CALL STATE
========================================================= */

window.getCurrentCaller = () => currentCaller;

window.setCurrentCaller = (username) => {

    currentCaller = username;

};

window.setCallInProgress = (value) => {

    callInProgress = value;

};

window.isCallInProgress = () => {

    return callInProgress;

};

/* =========================================================
   BEFORE UNLOAD
========================================================= */

window.addEventListener("beforeunload", () => {

    if (

        socket &&

        socket.connected &&

        currentCaller

    ) {

        socket.emit(

            "end-call",

            {

                to: currentCaller,
                call_id: window.callId

            }

        );

    }

});

/* =========================================================
   READY
========================================================= */

window.localStream = null;

window.peerConnection = null;



console.log(" call_listener.js loaded");
