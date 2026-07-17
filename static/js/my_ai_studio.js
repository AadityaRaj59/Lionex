/* ==========================================
   MYSTUDIO
========================================== */

document.addEventListener("DOMContentLoaded", () => {

    /* ==========================================
       HERO LOADER
    ========================================== */

    document.body.animate(
        [
            {
                opacity: 0,
                transform: "translateY(20px)"
            },
            {
                opacity: 1,
                transform: "translateY(0)"
            }
        ],
        {
            duration: 700,
            easing: "ease-out",
            fill: "forwards"
        }
    );



    /* ==========================================
       SCROLL REVEAL
    ========================================== */

    const observer = new IntersectionObserver((entries) => {

        entries.forEach(entry => {

            if (entry.isIntersecting) {

                entry.target.animate(
                    [
                        {
                            opacity: 0,
                            transform: "translateY(35px)"
                        },
                        {
                            opacity: 1,
                            transform: "translateY(0)"
                        }
                    ],
                    {
                        duration: 650,
                        easing: "ease-out",
                        fill: "forwards"
                    }
                );

                observer.unobserve(entry.target);

            }

        });

    }, {

        threshold: .15

    });

    document.querySelectorAll(
        ".hero-section,.tool-card,.creation-card"
    ).forEach(card => observer.observe(card));



    /* ==========================================
       VIDEO HOVER
    ========================================== */

    document.querySelectorAll(".video-card").forEach(card => {

        const video = card.querySelector("video");

        if (!video) return;

        card.addEventListener("mouseenter", () => {

            video.play();

        });

        card.addEventListener("mouseleave", () => {

            video.pause();

            video.currentTime = 0;

        });

    });



    /* ==========================================
       MOBILE TAP VIDEO
    ========================================== */

    document.querySelectorAll(".video-card").forEach(card => {

        const video = card.querySelector("video");

        const playBtn = card.querySelector(".play-btn");

        if (!video) return;

        playBtn.addEventListener("click", e => {

            e.stopPropagation();

            if (video.paused) {

                video.play();

                playBtn.innerHTML =
                    '<i class="fa-solid fa-pause"></i>';

            }

            else {

                video.pause();

                playBtn.innerHTML =
                    '<i class="fa-solid fa-play"></i>';

            }

        });

    });



    /* ==========================================
       RIPPLE BUTTONS
    ========================================== */

    document.querySelectorAll("button").forEach(button => {

        button.addEventListener("click", function (e) {

            const ripple = document.createElement("span");

            ripple.className = "ripple";

            const rect = this.getBoundingClientRect();

            ripple.style.left =
                (e.clientX - rect.left) + "px";

            ripple.style.top =
                (e.clientY - rect.top) + "px";

            this.appendChild(ripple);

            setTimeout(() => {

                ripple.remove();

            }, 600);

        });

    });



    /* ==========================================
       PARALLAX HERO
    ========================================== */

    const heroImage = document.querySelector(".hero-right img");

    document.addEventListener("mousemove", e => {

        if (!heroImage) return;

        const x =
            (window.innerWidth / 2 - e.clientX) / 45;

        const y =
            (window.innerHeight / 2 - e.clientY) / 45;

        heroImage.style.transform =
            `translate(${x}px,${y}px)`;

    });

});
