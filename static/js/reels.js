lucide.createIcons();
let soundEnabled = true;

console.log("Lionex Reels Loaded");

// =============================
// Autoplay
// =============================

const observer = new IntersectionObserver((entries) => {

    entries.forEach(entry => {

        const video = entry.target.querySelector(".reel-video");

        if (!video) return;

        if (entry.isIntersecting && entry.intersectionRatio >= 0.75) {

    video.muted = !soundEnabled;
    video.play().catch(() => {});

} else {

    video.pause();

}

    });

}, {
    threshold: 0.75
});

document.querySelectorAll(".reel").forEach(reel => {
    observer.observe(reel);
});

// =============================
// Add View
// =============================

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
// =============================
// Double Tap Like
// =============================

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
