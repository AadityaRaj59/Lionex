lucide.createIcons();
let soundEnabled = true;

console.log("Lionex Reels Loaded");

const observer = new IntersectionObserver((entries) => {

    entries.forEach(entry => {

        const video = entry.target.querySelector(".reel-video");

        if (!video) return;

        if (entry.isIntersecting && entry.intersectionRatio >= 0.6) {

            video.muted = !soundEnabled;

            video.play().catch(console.error);

        } else {

            video.pause();

            video.currentTime = 0;

        }

    });

}, {
    threshold: 0.6
});

document.querySelectorAll(".reel").forEach(reel => {
    observer.observe(reel);
});


document.querySelectorAll(".reel-video").forEach(video => {

    let viewed = false;

    video.addEventListener("timeupdate", async () => {

        if (viewed) return;

        if (video.currentTime < 3) return;

        viewed = true;

        try {

            const response = await fetch("/api/reels/view", {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({

                    reel_id: video.closest(".reel").dataset.reelId

                })

            });

            if (!response.ok) {

                viewed = false;

                return;

            }

        } catch (err) {

            viewed = false;

            console.error("Failed to record reel view:", err);

        }

    });

});


document.querySelectorAll(".reel-video").forEach(video => {

    let lastTap = 0;

    video.addEventListener("click", async () => {

        const now = Date.now();

        if (now - lastTap < 300) {

            const reel = video.closest(".reel");

            const heart = reel.querySelector(".heart-overlay");

            heart.classList.add("show");

            setTimeout(() => {
                heart.classList.remove("show");
            }, 800);

            try {

                const response = await fetch("/api/reels/like", {

                    method: "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify({
                        reel_id: reel.dataset.reelId
                    })

                });

                const data = await response.json();

                const button = reel.querySelector(".like-btn");

                if (button) {

                    button.classList.add("liked");

                    const count = button.querySelector("span");

                    if (count)
                        count.textContent = data.likes;

                }

            } catch (err) {

                console.error(err);

            }

        }

        lastTap = now;

    });

});

// =============================
// Like Button
// =============================

document.querySelectorAll(".like-btn").forEach(button => {

    button.addEventListener("click", async (e) => {

        e.stopPropagation();

        const reel = button.closest(".reel");

        const reelId = reel.dataset.reelId;

        const liked = button.classList.contains("liked");

        const endpoint = liked
            ? "/api/reels/unlike"
            : "/api/reels/like";

        try {

            const response = await fetch(endpoint, {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    reel_id: reelId
                })

            });

            if (!response.ok) return;

            const data = await response.json();

            button.classList.toggle("liked", data.liked);

const count = button.querySelector("span");

if (count) {
    count.textContent = data.likes;
}

        } catch (err) {

            console.error(err);

        }

    });

});

document.querySelectorAll(".mute-btn").forEach(button => {

    button.addEventListener("click", (e) => {

        e.preventDefault();
        e.stopPropagation();

        soundEnabled = !soundEnabled;

        document.querySelectorAll(".reel-video").forEach(video => {

    video.muted = !soundEnabled;

    if (!video.paused) {
        video.play().catch(() => {});
    }

});

        document.querySelectorAll(".mute-btn").forEach(btn => {

            btn.innerHTML = soundEnabled
                ? '<i data-lucide="volume-2"></i>'
                : '<i data-lucide="volume-x"></i>';

        });

        lucide.createIcons();

    });

});

/* ==========================================
   COMMENTS SHEET
========================================== */

const commentsSheet = document.getElementById("comments-sheet");

const closeComments = document.getElementById("close-comments");

document.querySelectorAll(".comment-btn").forEach(button => {

    button.addEventListener("click", (e) => {

        e.preventDefault();

        e.stopPropagation();

        commentsSheet.classList.remove("hidden");

        commentsSheet.classList.add("open");

        const reelsFeed = document.querySelector(".reels-feed");

        reelsFeed.style.overflow = "hidden";

    });

});

closeComments?.addEventListener("click", () => {

    commentsSheet.classList.remove("open");

    commentsSheet.classList.add("hidden");

    document.body.style.overflow = "";

});

commentsSheet?.addEventListener("click", (e) => {

    if (e.target === commentsSheet) {

        commentsSheet.classList.remove("open");

        commentsSheet.classList.add("hidden");

        document.body.style.overflow = "";

    }

});

/* ==========================================
   VIDEO LOADER
========================================== */

document.querySelectorAll(".reel-video").forEach(video => {

    const loader = video.parentElement.querySelector(".video-loader");

    if (!loader) return;

    const hideLoader = () => {
        loader.style.display = "none";
    };

    const showLoader = () => {
        loader.style.display = "flex";
    };

    video.addEventListener("loadeddata", hideLoader);

    video.addEventListener("playing", hideLoader);

    video.addEventListener("canplay", hideLoader);

    video.addEventListener("waiting", showLoader);

    video.addEventListener("loadstart", showLoader);

});

document.querySelectorAll(".reel-video").forEach(video => {

    [
        "loadstart",
        "loadeddata",
        "canplay",
        "playing",
        "waiting",
        "pause",
        "ended",
        "error"
    ].forEach(event => {

        video.addEventListener(event, () => {

            console.log(
                event,
                "time:",
                video.currentTime
            );

        });

    });

});
