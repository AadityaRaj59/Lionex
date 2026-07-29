lucide.createIcons();

console.log("Lionex Reels Loaded");



const observer = new IntersectionObserver((entries) => {

    entries.forEach(entry => {

        const video = entry.target.querySelector(".reel-video");

        if (!video) return;

        if (entry.isIntersecting && entry.intersectionRatio >= 0.75) {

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

document.querySelectorAll(".reel-video").forEach(video => {

    let viewed = false;

    video.addEventListener("timeupdate", () => {

        if (viewed) return;

        if (video.currentTime >= 3) {

            viewed = true;

            fetch(`/api/reels/${video.closest(".reel").dataset.reelId}/view`, {

                method: "POST"

            });

        }

    });

});

document.querySelectorAll(".reel-video").forEach(video => {

    let lastTap = 0;

    video.addEventListener("click", () => {

        const now = Date.now();

        if (now - lastTap < 300) {

            const reel = video.closest(".reel");

            const heart = reel.querySelector(".heart-overlay");

            heart.classList.add("show");

            setTimeout(() => {

                heart.classList.remove("show");

            }, 800);

            fetch(`/api/reels/${reel.dataset.reelId}/like`, {

                method: "POST"

            });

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

        try {

            const response = await fetch(`/api/reels/${reelId}/like`, {

                method: "POST"

            });

            if (!response.ok) return;

            const data = await response.json();

            const icon = button.querySelector("i");
            const count = button.querySelector("span");

            icon.setAttribute(
                "data-lucide",
                data.liked ? "heart-off" : "heart"
            );

            count.textContent = data.like_count;

            lucide.createIcons();

        } catch(err) {

            console.error(err);

        }

    });

});
