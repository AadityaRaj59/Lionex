"use strict";

/* =========================================================
   LIONEX / MYSTUDIO — SHARED GENERATION EXPERIENCE
   1-bit cinematic pixel-art canvas animation

   Used by:
   - Image Generation
   - Video Generation

   No external animation library required.
========================================================= */

(() => {

    class LionexGenerationAnimation {

        constructor() {

            this.container = null;
            this.canvas = null;
            this.ctx = null;

            this.wrapper = null;
            this.raf = null;

            this.running = false;
            this.progress = 0;
            this.displayProgress = 0;

            this.mode = "image";

            this.width = 0;
            this.height = 0;
            this.dpr = 1;

            this.startTime = 0;
            this.lastTime = 0;

            this.raindrops = [];
            this.clouds = [];
            this.grass = [];
            this.birds = [];

            this.lightning = 0;
            this.nextLightning = 0;

            this.statusText =
                "Building your creation...";

            this.resizeHandler =
                this.resize.bind(this);
        }


        /* =====================================================
           START
        ====================================================== */

        start(options = {}) {

            this.stop(true);

            this.container =
                typeof options.container === "string"
                    ? document.querySelector(options.container)
                    : options.container;

            if (!this.container) {

                console.warn(
                    "LionexGeneration: output container not found."
                );

                return;
            }

            this.mode =
                options.mode === "video"
                    ? "video"
                    : "image";

            this.progress = 0;
            this.displayProgress = 0;

            this.statusText =
                options.status ||
                "Building your creation...";

            this.createDOM();

            this.resize();

            this.createScene();

            this.running = true;

            this.startTime =
                performance.now();

            this.lastTime =
                this.startTime;

            this.nextLightning =
                this.startTime +
                7000 +
                Math.random() * 9000;

            window.addEventListener(
                "resize",
                this.resizeHandler
            );

            this.loop(
                this.startTime
            );
        }


        /* =====================================================
           CREATE DOM
        ====================================================== */

        createDOM() {

            this.wrapper =
                document.createElement("div");

            this.wrapper.className =
                "lionex-generation-scene";

            this.wrapper.innerHTML = `
                <canvas
                    class="lionex-generation-canvas"
                    aria-label="MyStudio generation animation"
                ></canvas>

                <div class="lionex-generation-brand">
                    <div class="lionex-generation-mark">◇</div>

                    <div>
                        <strong>LIONEX</strong>
                        <span>MYSTUDIO</span>
                    </div>
                </div>

                <div class="lionex-generation-progress-ui">

                    <span class="lionex-generation-type">
                        ${
                            this.mode === "video"
                                ? "VIDEO GENERATION"
                                : "IMAGE GENERATION"
                        }
                    </span>

                    <strong
                        class="lionex-generation-percent"
                    >
                        0%
                    </strong>

                    <span
                        class="lionex-generation-generated"
                    >
                        GENERATED
                    </span>

                    <div
                        class="lionex-generation-bar"
                    >
                        <div
                            class="lionex-generation-bar-fill"
                        ></div>
                    </div>

                    <span
                        class="lionex-generation-status"
                    >
                        ${this.escapeHTML(
                            this.statusText
                        )}
                    </span>

                </div>

                <div class="lionex-generation-footer">

                    <span
                        class="lionex-generation-message"
                    >
                        ✦ Please wait, magic is happening...
                    </span>

                    <span>
                        Powered by Lionex AI
                    </span>

                </div>
            `;


/*
 * Keep all existing output states.
 * Mount the generation scene as an overlay.
 */

if (getComputedStyle(this.container).position === "static") {
    this.container.style.position = "relative";
}

this.container.appendChild(this.wrapper);

this.canvas =
    this.wrapper.querySelector(
        ".lionex-generation-canvas"
    );

this.ctx =
    this.canvas.getContext(
        "2d",
        {
            alpha: false
        }
    );

            this.percentElement =
                this.wrapper.querySelector(
                    ".lionex-generation-percent"
                );

            this.statusElement =
                this.wrapper.querySelector(
                    ".lionex-generation-status"
                );

            this.barFill =
                this.wrapper.querySelector(
                    ".lionex-generation-bar-fill"
                );

            this.injectStyles();
        }


        /* =====================================================
           MINIMAL STYLES

           Kept here intentionally so Image and Video share
           exactly one animation implementation.
        ====================================================== */

        injectStyles() {

            if (
                document.getElementById(
                    "lionex-generation-styles"
                )
            ) {
                return;
            }

            const style =
                document.createElement("style");

            style.id =
                "lionex-generation-styles";

            style.textContent = `

                .lionex-generation-scene {
                    position: absolute;
                    inset: 0;
                    overflow: hidden;
                    background: #050505;
                    color: #f5f5f5;
                    font-family:
                        "Courier New",
                        monospace;
                    z-index: 20;
                    opacity: 0;
                    animation:
                        lionexSceneEnter
                        .35s ease forwards;
                }

                .lionex-generation-canvas {
                    position: absolute;
                    inset: 0;
                    width: 100%;
                    height: 100%;
                    display: block;
                    image-rendering: pixelated;
                }

                .lionex-generation-brand {
                    position: absolute;
                    top: 28px;
                    left: 30px;
                    display: flex;
                    align-items: center;
                    gap: 11px;
                    z-index: 3;
                    text-shadow:
                        0 2px 4px #000;
                }

                .lionex-generation-mark {
                    width: 39px;
                    height: 39px;
                    display: grid;
                    place-items: center;
                    border: 2px solid
                        rgba(255,255,255,.82);
                    font-size: 25px;
                    background:
                        rgba(0,0,0,.35);
                }

                .lionex-generation-brand strong {
                    display: block;
                    font-size: 18px;
                    letter-spacing: 3px;
                    line-height: 1;
                }

                .lionex-generation-brand span {
                    display: block;
                    margin-top: 5px;
                    color:
                        rgba(255,255,255,.62);
                    font-size: 10px;
                    letter-spacing: 2px;
                }

                .lionex-generation-progress-ui {
                    position: absolute;
                    top: 27px;
                    right: 30px;
                    width: min(
                        230px,
                        calc(100% - 60px)
                    );
                    text-align: right;
                    z-index: 3;
                    text-shadow:
                        0 2px 5px #000;
                }

                .lionex-generation-type {
                    display: block;
                    margin-bottom: 8px;
                    color:
                        rgba(255,255,255,.72);
                    font-size: 10px;
                    letter-spacing: 2px;
                }

                .lionex-generation-percent {
                    display: block;
                    font-size:
                        clamp(
                            38px,
                            6vw,
                            74px
                        );
                    line-height: .9;
                    letter-spacing: -4px;
                }

                .lionex-generation-generated {
                    display: block;
                    margin-top: 8px;
                    font-size: 13px;
                    letter-spacing: 4px;
                }

                .lionex-generation-bar {
                    height: 7px;
                    margin-top: 13px;
                    padding: 1px;
                    border:
                        1px solid
                        rgba(255,255,255,.45);
                    background:
                        rgba(0,0,0,.5);
                }

                .lionex-generation-bar-fill {
                    width: 0%;
                    height: 100%;
                    background: #f2f2f2;
                    transition:
                        width .35s ease;
                }

                .lionex-generation-status {
                    display: block;
                    margin-top: 9px;
                    color:
                        rgba(255,255,255,.72);
                    font-size: 10px;
                    line-height: 1.5;
                }

                .lionex-generation-footer {
                    position: absolute;
                    left: 28px;
                    right: 28px;
                    bottom: 21px;
                    display: flex;
                    justify-content:
                        space-between;
                    align-items: center;
                    gap: 20px;
                    color:
                        rgba(255,255,255,.7);
                    font-size: 9px;
                    letter-spacing: .5px;
                    z-index: 3;
                    text-shadow:
                        0 2px 4px #000;
                }

                .lionex-generation-scene.complete {
                    animation:
                        lionexSceneComplete
                        .7s cubic-bezier(
                            .2,.8,.2,1
                        )
                        forwards;
                }

                @keyframes lionexSceneEnter {

                    from {
                        opacity: 0;
                        transform:
                            scale(1.015);
                    }

                    to {
                        opacity: 1;
                        transform:
                            scale(1);
                    }

                }

                @keyframes lionexSceneComplete {

                    0% {
                        opacity: 1;
                        filter:
                            brightness(1);
                    }

                    35% {
                        opacity: 1;
                        filter:
                            brightness(2.5);
                    }

                    100% {
                        opacity: 0;
                        filter:
                            brightness(4);
                        transform:
                            scale(1.025);
                    }

                }

                @media (
                    max-width: 700px
                ) {

                    .lionex-generation-brand {
                        top: 18px;
                        left: 18px;
                    }

                    .lionex-generation-progress-ui {
                        top: 18px;
                        right: 18px;
                        width: 150px;
                    }

                    .lionex-generation-percent {
                        font-size: 42px;
                    }

                    .lionex-generation-footer {
                        left: 18px;
                        right: 18px;
                        bottom: 15px;
                    }

                    .lionex-generation-footer
                    span:last-child {
                        display: none;
                    }

                }

            `;

            document.head.appendChild(
                style
            );
        }


        /* =====================================================
           RESIZE
        ====================================================== */

        resize() {

            if (
                !this.canvas ||
                !this.container
            ) {
                return;
            }

            const rect =
                this.container
                    .getBoundingClientRect();

            this.width =
                Math.max(
                    320,
                    rect.width
                );

            this.height =
                Math.max(
                    300,
                    rect.height
                );

            this.dpr =
                Math.min(
                    window.devicePixelRatio || 1,
                    2
                );

            this.canvas.width =
                this.width *
                this.dpr;

            this.canvas.height =
                this.height *
                this.dpr;

            this.canvas.style.width =
                `${this.width}px`;

            this.canvas.style.height =
                `${this.height}px`;

            this.ctx.setTransform(
                this.dpr,
                0,
                0,
                this.dpr,
                0,
                0
            );

            this.ctx.imageSmoothingEnabled =
                false;

            this.createScene();
        }


        /* =====================================================
           SCENE DATA
        ====================================================== */

        createScene() {

            this.createRain();
            this.createClouds();
            this.createGrass();

            this.birds = [];
        }


        createRain() {

            const count =
                Math.floor(
                    this.width / 5
                );

            this.raindrops =
                Array.from(
                    {
                        length:
                            Math.min(
                                count,
                                260
                            )
                    },
                    () => ({

                        x:
                            Math.random() *
                            this.width,

                        y:
                            Math.random() *
                            this.height,

                        length:
                            5 +
                            Math.random() * 12,

                        speed:
                            250 +
                            Math.random() * 260,

                        depth:
                            .25 +
                            Math.random() * .75

                    })
                );
        }


        createClouds() {

            this.clouds = [

                {
                    x:
                        this.width * .08,

                    y:
                        this.height * .17,

                    scale:
                        1.25,

                    speed:
                        3.5
                },

                {
                    x:
                        this.width * .43,

                    y:
                        this.height * .10,

                    scale:
                        .9,

                    speed:
                        2.4
                },

                {
                    x:
                        this.width * .67,

                    y:
                        this.height * .27,

                    scale:
                        .75,

                    speed:
                        4.1
                }

            ];
        }


        createGrass() {

            const count =
                Math.min(
                    340,
                    Math.floor(
                        this.width / 3
                    )
                );

            this.grass =
                Array.from(
                    {
                        length:
                            count
                    },
                    (_, index) => ({

                        x:
                            (
                                index /
                                count
                            ) *
                            this.width,

                        height:
                            8 +
                            Math.random() * 30,

                        phase:
                            Math.random() *
                            Math.PI * 2,

                        speed:
                            .6 +
                            Math.random() *
                            1.2

                    })
                );
        }


        /* =====================================================
           LOOP
        ====================================================== */

        loop(timestamp) {

            if (!this.running) {
                return;
            }

            const dt =
                Math.min(
                    .04,
                    (
                        timestamp -
                        this.lastTime
                    ) / 1000
                );

            this.lastTime =
                timestamp;

            this.update(
                dt,
                timestamp
            );

            this.draw(
                timestamp
            );

            this.raf =
                requestAnimationFrame(
                    time =>
                        this.loop(time)
                );
        }


        /* =====================================================
           UPDATE
        ====================================================== */

        update(
            dt,
            timestamp
        ) {

            this.displayProgress +=
                (
                    this.progress -
                    this.displayProgress
                ) * .045;

            this.updateProgressUI();


            /* Rain */

            for (
                const drop
                of this.raindrops
            ) {

                drop.x -=
                    drop.speed *
                    .28 *
                    dt;

                drop.y +=
                    drop.speed *
                    dt;

                if (
                    drop.y >
                    this.height + 20 ||
                    drop.x < -30
                ) {

                    drop.x =
                        Math.random() *
                        this.width +
                        40;

                    drop.y =
                        -20 -
                        Math.random() *
                        100;

                }
            }


            /* Clouds */

            for (
                const cloud
                of this.clouds
            ) {

                cloud.x +=
                    cloud.speed *
                    dt;

                if (
                    cloud.x >
                    this.width + 200
                ) {

                    cloud.x =
                        -250;

                }
            }


            /* Birds */

            if (
                Math.random() <
                .0007
            ) {

                this.birds.push({

                    x:
                        this.width + 20,

                    y:
                        this.height *
                        (
                            .25 +
                            Math.random() *
                            .18
                        ),

                    speed:
                        25 +
                        Math.random() *
                        20,

                    phase:
                        Math.random() *
                        Math.PI * 2

                });
            }


            for (
                const bird
                of this.birds
            ) {

                bird.x -=
                    bird.speed *
                    dt;

                bird.phase +=
                    dt * 7;

            }


            this.birds =
                this.birds.filter(
                    bird =>
                        bird.x > -30
                );


            /* Lightning */

            if (
                timestamp >
                this.nextLightning
            ) {

                this.lightning =
                    1;

                this.nextLightning =
                    timestamp +
                    9000 +
                    Math.random() *
                    14000;

            }

            this.lightning =
                Math.max(
                    0,
                    this.lightning -
                    dt * 4.5
                );
        }


        /* =====================================================
           DRAW
        ====================================================== */

        draw(timestamp) {

            const ctx =
                this.ctx;

            const w =
                this.width;

            const h =
                this.height;

            const time =
                timestamp / 1000;


            /* Sky */

            ctx.fillStyle =
                "#050505";

            ctx.fillRect(
                0,
                0,
                w,
                h
            );


            /* Subtle pixel sky */

            this.drawSkyNoise(
                time
            );


            /* Distant horizon */

            this.drawHorizon();


            /* Clouds */

            for (
                const cloud
                of this.clouds
            ) {

                this.drawCloud(
                    cloud
                );

            }


            /* Lightning glow */

            if (
                this.lightning > 0
            ) {

                ctx.fillStyle =
                    `rgba(
                        255,
                        255,
                        255,
                        ${
                            this.lightning *
                            .13
                        }
                    )`;

                ctx.fillRect(
                    0,
                    0,
                    w,
                    h
                );

            }


            /* Rain behind subject */

            this.drawRain();


            /* Midground */

            this.drawFields(
                time
            );


            /* Girl */

            this.drawGirl(
                time
            );


            /* Foreground grass */

            this.drawGrass(
                time
            );


            /* Birds */

            this.drawBirds();


            /* Pixel vignette */

            this.drawVignette();
        }


        /* =====================================================
           SKY
        ====================================================== */

        drawSkyNoise(time) {

            const ctx =
                this.ctx;

            ctx.fillStyle =
                "rgba(255,255,255,.14)";

            const spacing =
                42;

            for (
                let x = 20;
                x < this.width;
                x += spacing
            ) {

                const offset =
                    Math.floor(
                        (
                            Math.sin(
                                x * .05 +
                                time * .03
                            ) +
                            1
                        ) *
                        18
                    );

                ctx.fillRect(
                    x,
                    25 + offset,
                    2,
                    2
                );

            }
        }


        /* =====================================================
           CLOUDS
        ====================================================== */

        drawCloud(cloud) {

            const ctx =
                this.ctx;

            const x =
                cloud.x;

            const y =
                cloud.y;

            const s =
                cloud.scale;

            ctx.save();

            ctx.translate(
                x,
                y
            );

            ctx.scale(
                s,
                s
            );

            const blocks = [

                [-75, 16, 165, 14],

                [-56, 1, 125, 20],

                [-34, -13, 76, 26],

                [-5, -25, 48, 30],

                [35, 0, 72, 22]

            ];

            ctx.fillStyle =
                "#353535";

            for (
                const [
                    bx,
                    by,
                    bw,
                    bh
                ]
                of blocks
            ) {

                ctx.fillRect(
                    bx,
                    by,
                    bw,
                    bh
                );

            }

            ctx.fillStyle =
                "#666";

            ctx.fillRect(
                -46,
                2,
                84,
                5
            );

            ctx.fillRect(
                -17,
                -12,
                50,
                5
            );

            ctx.fillStyle =
                "#1b1b1b";

            ctx.fillRect(
                -76,
                24,
                184,
                7
            );

            ctx.restore();
        }


        /* =====================================================
           HORIZON
        ====================================================== */

        drawHorizon() {

            const ctx =
                this.ctx;

            const h =
                this.height;

            ctx.fillStyle =
                "#111";

            ctx.beginPath();

            ctx.moveTo(
                0,
                h * .58
            );

            for (
                let x = 0;
                x <= this.width;
                x += 30
            ) {

                const y =

                    h * .56 +

                    Math.sin(
                        x * .018
                    ) * 12 +

                    Math.sin(
                        x * .043
                    ) * 5;

                ctx.lineTo(
                    x,
                    y
                );

            }

            ctx.lineTo(
                this.width,
                h
            );

            ctx.lineTo(
                0,
                h
            );

            ctx.closePath();

            ctx.fill();


            ctx.fillStyle =
                "#3b3b3b";

            ctx.fillRect(
                0,
                h * .62,
                this.width,
                2
            );

            ctx.fillStyle =
                "#1d1d1d";

            ctx.fillRect(
                0,
                h * .65,
                this.width,
                8
            );
        }


        /* =====================================================
           FIELDS
        ====================================================== */

        drawFields(time) {

            const ctx =
                this.ctx;

            const h =
                this.height;

            ctx.fillStyle =
                "#0b0b0b";

            ctx.fillRect(
                0,
                h * .64,
                this.width,
                h * .36
            );


            for (
                let y =
                    h * .67;
                y <
                    h * .9;
                y += 13
            ) {

                ctx.fillStyle =
                    y % 26 < 10
                        ? "#242424"
                        : "#171717";

                ctx.fillRect(
                    0,
                    y,
                    this.width,
                    4
                );

            }


            /* Wind streaks */

            ctx.strokeStyle =
                "rgba(255,255,255,.15)";

            ctx.lineWidth = 1;

            for (
                let i = 0;
                i < 16;
                i++
            ) {

                const x =

                    (
                        i * 97 +
                        time * 18
                    ) %
                    (
                        this.width +
                        100
                    ) -
                    50;

                const y =

                    this.height *
                    (
                        .66 +
                        (
                            i % 5
                        ) * .035
                    );

                ctx.beginPath();

                ctx.moveTo(
                    x,
                    y
                );

                ctx.lineTo(
                    x + 42,
                    y - 3
                );

                ctx.stroke();

            }
        }


        /* =====================================================
           RAIN
        ====================================================== */

        drawRain() {

            const ctx =
                this.ctx;

            ctx.lineWidth = 1;

            for (
                const drop
                of this.raindrops
            ) {

                ctx.strokeStyle =
                    `rgba(
                        240,
                        240,
                        240,
                        ${
                            .18 +
                            drop.depth *
                            .55
                        }
                    )`;

                ctx.beginPath();

                ctx.moveTo(
                    Math.round(
                        drop.x
                    ),
                    Math.round(
                        drop.y
                    )
                );

                ctx.lineTo(
                    Math.round(
                        drop.x -
                        drop.length *
                        .35
                    ),
                    Math.round(
                        drop.y +
                        drop.length
                    )
                );

                ctx.stroke();

            }
        }

/* =====================================================
   CAT — PIXEL STORM COMPANION

   A calm cat sitting in the grass, facing the storm.
   Animated:
   - breathing
   - tail movement
   - ear twitch
   - subtle head reaction during lightning
===================================================== */

drawCat(time) {

    const ctx = this.ctx;

    const scale = Math.max(
        0.72,
        Math.min(
            1.18,
            this.width / 1050
        )
    );

    /*
     * Position the cat slightly left of center.
     */
    const x =
        this.width * 0.35;

    const ground =
        this.height * 0.81;


    /* =================================================
       MOTION
    ================================================= */

    const breathe =
        Math.sin(
            time * 1.8
        ) * 1.2;

    const tailWave =
        Math.sin(
            time * 1.15
        );

    const tailWave2 =
        Math.sin(
            time * 1.55 + 1.2
        );

    /*
     * Occasional ear twitch.
     */
    const twitchCycle =
        time % 8;

    const earTwitch =
        twitchCycle > 6.9 &&
        twitchCycle < 7.25
            ? Math.sin(
                twitchCycle * 45
            ) * 3
            : 0;

    /*
     * Tiny reaction during lightning.
     */
    const lightningReaction =
        this.lightning > 0.35
            ? -1.5
            : 0;


    ctx.save();

    ctx.translate(
        Math.round(x),
        Math.round(
            ground +
            lightningReaction
        )
    );

    ctx.scale(
        scale,
        scale
    );

    ctx.lineJoin =
        "miter";

    ctx.lineCap =
        "square";


    /* =================================================
       TAIL — DRAW FIRST SO IT SITS BEHIND BODY
    ================================================= */

    ctx.strokeStyle =
        "#101010";

    ctx.lineWidth = 18;

    ctx.beginPath();

    ctx.moveTo(
        31,
        15
    );

    ctx.bezierCurveTo(

        70,
        25,

        91 +
        tailWave * 10,

        19,

        103 +
        tailWave * 14,

        1

    );

    ctx.bezierCurveTo(

        113 +
        tailWave2 * 8,

        -13,

        102 +
        tailWave * 7,

        -22,

        91 +
        tailWave2 * 5,

        -16

    );

    ctx.stroke();


    /*
     * Tail edge highlight.
     */
    ctx.strokeStyle =
        "#555";

    ctx.lineWidth = 2;

    ctx.beginPath();

    ctx.moveTo(
        38,
        10
    );

    ctx.bezierCurveTo(

        72,
        18,

        91 +
        tailWave * 10,

        12,

        101 +
        tailWave * 13,

        -2

    );

    ctx.stroke();


    /* =================================================
       BODY

       Pear-shaped sitting silhouette.
    ================================================= */

    ctx.fillStyle =
        "#0b0b0b";

    ctx.beginPath();

    /*
     * Neck / upper body.
     */
    ctx.moveTo(
        -19,
        -69 + breathe
    );

    ctx.quadraticCurveTo(
        -35,
        -51,
        -39,
        -23
    );

    /*
     * Left haunch.
     */
    ctx.quadraticCurveTo(
        -45,
        4,
        -53,
        24
    );

    ctx.quadraticCurveTo(
        -48,
        39,
        -27,
        42
    );

    /*
     * Bottom.
     */
    ctx.lineTo(
        28,
        42
    );

    /*
     * Right haunch.
     */
    ctx.quadraticCurveTo(
        47,
        37,
        46,
        20
    );

    ctx.quadraticCurveTo(
        41,
        -7,
        34,
        -31
    );

    /*
     * Shoulder.
     */
    ctx.quadraticCurveTo(
        29,
        -56,
        17,
        -69 + breathe
    );

    ctx.closePath();

    ctx.fill();


    /* =================================================
       CHEST / SHOULDER SHADOW
    ================================================= */

    ctx.fillStyle =
        "#151515";

    ctx.beginPath();

    ctx.moveTo(
        -8,
        -63 + breathe
    );

    ctx.quadraticCurveTo(
        -20,
        -34,
        -17,
        -4
    );

    ctx.quadraticCurveTo(
        -15,
        20,
        -23,
        37
    );

    ctx.lineTo(
        3,
        39
    );

    ctx.quadraticCurveTo(
        12,
        5,
        8,
        -28
    );

    ctx.quadraticCurveTo(
        6,
        -50,
        -8,
        -63 + breathe
    );

    ctx.closePath();

    ctx.fill();


    /* =================================================
       HEAD

       Cat faces away toward the horizon.
    ================================================= */

    ctx.fillStyle =
        "#101010";

    ctx.beginPath();

    ctx.moveTo(
        -27,
        -102 + breathe
    );

    ctx.quadraticCurveTo(
        -24,
        -120,
        -8,
        -126 + breathe
    );

    ctx.quadraticCurveTo(
        10,
        -131,
        27,
        -119
    );

    ctx.quadraticCurveTo(
        35,
        -108,
        31,
        -91
    );

    ctx.quadraticCurveTo(
        27,
        -76,
        14,
        -68 + breathe
    );

    ctx.lineTo(
        -15,
        -69 + breathe
    );

    ctx.quadraticCurveTo(
        -29,
        -80,
        -27,
        -102 + breathe
    );

    ctx.closePath();

    ctx.fill();


    /* =================================================
       LEFT EAR
    ================================================= */

    ctx.fillStyle =
        "#101010";

    ctx.beginPath();

    ctx.moveTo(
        -24,
        -113 + breathe
    );

    ctx.lineTo(
        -29,
        -151 +
        breathe +
        earTwitch
    );

    ctx.lineTo(
        -4,
        -128 + breathe
    );

    ctx.closePath();

    ctx.fill();


    /* =================================================
       RIGHT EAR
    ================================================= */

    ctx.beginPath();

    ctx.moveTo(
        10,
        -128 + breathe
    );

    ctx.lineTo(
        32,
        -151 + breathe
    );

    ctx.lineTo(
        29,
        -111 + breathe
    );

    ctx.closePath();

    ctx.fill();


    /* =================================================
       INNER EAR HIGHLIGHTS
    ================================================= */

    ctx.fillStyle =
        "#444";

    ctx.beginPath();

    ctx.moveTo(
        -23,
        -121 + breathe
    );

    ctx.lineTo(
        -26,
        -142 +
        breathe +
        earTwitch * 0.7
    );

    ctx.lineTo(
        -10,
        -127 + breathe
    );

    ctx.closePath();

    ctx.fill();


    ctx.beginPath();

    ctx.moveTo(
        16,
        -127 + breathe
    );

    ctx.lineTo(
        28,
        -142 + breathe
    );

    ctx.lineTo(
        26,
        -119 + breathe
    );

    ctx.closePath();

    ctx.fill();


    /* =================================================
       BACK-OF-HEAD PIXEL HIGHLIGHTS

       No face/eyes because cat is looking away.
    ================================================= */

    ctx.strokeStyle =
        "#626262";

    ctx.lineWidth = 2;

    ctx.beginPath();

    ctx.moveTo(
        -19,
        -111 + breathe
    );

    ctx.quadraticCurveTo(
        -4,
        -121,
        13,
        -116 + breathe
    );

    ctx.stroke();


    ctx.fillStyle =
        "#777";

    ctx.fillRect(
        22,
        -106 + breathe,
        3,
        12
    );


    /* =================================================
       BACK HIGHLIGHT
    ================================================= */

    ctx.strokeStyle =
        "#555";

    ctx.lineWidth = 2;

    ctx.beginPath();

    ctx.moveTo(
        18,
        -66 + breathe
    );

    ctx.quadraticCurveTo(
        31,
        -42,
        33,
        -15
    );

    ctx.quadraticCurveTo(
        37,
        10,
        29,
        31
    );

    ctx.stroke();


    /* =================================================
       LEFT BODY RIM LIGHT
    ================================================= */

    ctx.strokeStyle =
        "#363636";

    ctx.lineWidth = 2;

    ctx.beginPath();

    ctx.moveTo(
        -18,
        -64 + breathe
    );

    ctx.quadraticCurveTo(
        -34,
        -43,
        -35,
        -19
    );

    ctx.quadraticCurveTo(
        -39,
        8,
        -45,
        23
    );

    ctx.stroke();


    /* =================================================
       FRONT PAWS

       Two simple paws visible beneath sitting body.
    ================================================= */

    ctx.fillStyle =
        "#111";

    ctx.beginPath();

    ctx.moveTo(
        -17,
        30
    );

    ctx.lineTo(
        -5,
        30
    );

    ctx.lineTo(
        -3,
        48
    );

    ctx.lineTo(
        -22,
        48
    );

    ctx.closePath();

    ctx.fill();


    ctx.beginPath();

    ctx.moveTo(
        8,
        29
    );

    ctx.lineTo(
        20,
        29
    );

    ctx.lineTo(
        24,
        48
    );

    ctx.lineTo(
        4,
        48
    );

    ctx.closePath();

    ctx.fill();


    /*
     * Paw highlights.
     */
    ctx.fillStyle =
        "#555";

    ctx.fillRect(
        -19,
        45,
        15,
        2
    );

    ctx.fillRect(
        7,
        45,
        15,
        2
    );


    /* =================================================
       SMALL PIXEL FUR DETAILS
    ================================================= */

    ctx.fillStyle =
        "#484848";

    ctx.fillRect(
        -28,
        -48,
        3,
        9
    );

    ctx.fillRect(
        29,
        -29,
        3,
        7
    );

    ctx.fillRect(
        -39,
        12,
        5,
        2
    );

    ctx.fillRect(
        34,
        17,
        5,
        2
    );


    /* =================================================
       GRASS OVERLAP

       Makes cat feel seated inside the field rather
       than pasted over it.
    ================================================= */

    ctx.strokeStyle =
        "#626262";

    ctx.lineWidth = 2;

    for (
        let i = 0;
        i < 17;
        i++
    ) {

        const gx =
            -62 +
            i * 9;

        const gh =
            8 +
            (
                (i * 11) % 20
            );

        const sway =
            Math.sin(
                time * 1.5 +
                i * 0.62
            ) * 3;

        ctx.beginPath();

        ctx.moveTo(
            gx,
            52
        );

        ctx.quadraticCurveTo(
            gx + sway * 0.5,
            41,
            gx + sway,
            52 - gh
        );

        ctx.stroke();

    }


    /* =================================================
       LIGHTNING RIM

       Briefly outlines the cat when lightning flashes.
    ================================================= */

    if (
        this.lightning > 0.15
    ) {

        ctx.strokeStyle =
            `rgba(
                255,
                255,
                255,
                ${
                    Math.min(
                        0.75,
                        this.lightning * 0.7
                    )
                }
            )`;

        ctx.lineWidth = 2;

        /*
         * Head outline.
         */
        ctx.beginPath();

        ctx.moveTo(
            -27,
            -104 + breathe
        );

        ctx.lineTo(
            -29,
            -151 +
            breathe +
            earTwitch
        );

        ctx.lineTo(
            -4,
            -128 + breathe
        );

        ctx.quadraticCurveTo(
            8,
            -133,
            15,
            -128 + breathe
        );

        ctx.lineTo(
            32,
            -151 + breathe
        );

        ctx.lineTo(
            29,
            -111 + breathe
        );

        ctx.quadraticCurveTo(
            37,
            -91,
            17,
            -69 + breathe
        );

        ctx.stroke();


        /*
         * Right body rim.
         */
        ctx.beginPath();

        ctx.moveTo(
            18,
            -68 + breathe
        );

        ctx.quadraticCurveTo(
            40,
            -37,
            45,
            11
        );

        ctx.quadraticCurveTo(
            48,
            33,
            28,
            42
        );

        ctx.stroke();

    }


    ctx.restore();
}

        /* =====================================================
           GRASS
        ====================================================== */

        drawGrass(time) {

            const ctx =
                this.ctx;

            const base =
                this.height * .83;

            ctx.strokeStyle =
                "#777";

            ctx.lineWidth = 1;

            for (
                const blade
                of this.grass
            ) {

                const sway =

                    Math.sin(

                        time *
                        blade.speed +

                        blade.phase

                    ) * 7;

                ctx.beginPath();

                ctx.moveTo(
                    blade.x,
                    this.height
                );

                ctx.quadraticCurveTo(

                    blade.x +
                    sway * .35,

                    base +
                    blade.height *
                    .3,

                    blade.x +
                    sway,

                    base -
                    blade.height

                );

                ctx.stroke();

            }


            ctx.fillStyle =
                "#0b0b0b";

            ctx.fillRect(
                0,
                this.height - 16,
                this.width,
                16
            );
        }


        /* =====================================================
           BIRDS
        ====================================================== */

        drawBirds() {

            const ctx =
                this.ctx;

            ctx.strokeStyle =
                "rgba(255,255,255,.72)";

            ctx.lineWidth = 2;

            for (
                const bird
                of this.birds
            ) {

                const flap =
                    Math.sin(
                        bird.phase
                    ) * 4;

                ctx.beginPath();

                ctx.moveTo(
                    bird.x - 8,
                    bird.y + flap
                );

                ctx.lineTo(
                    bird.x,
                    bird.y
                );

                ctx.lineTo(
                    bird.x + 8,
                    bird.y + flap
                );

                ctx.stroke();

            }
        }


        /* =====================================================
           VIGNETTE
        ====================================================== */

        drawVignette() {

            const gradient =
                this.ctx
                    .createRadialGradient(

                        this.width / 2,

                        this.height / 2,

                        this.height * .1,

                        this.width / 2,

                        this.height / 2,

                        Math.max(
                            this.width,
                            this.height
                        ) * .72

                    );

            gradient.addColorStop(
                0,
                "rgba(0,0,0,0)"
            );

            gradient.addColorStop(
                1,
                "rgba(0,0,0,.56)"
            );

            this.ctx.fillStyle =
                gradient;

            this.ctx.fillRect(
                0,
                0,
                this.width,
                this.height
            );
        }


        /* =====================================================
           PROGRESS
        ====================================================== */

        setProgress(
            value,
            status = null
        ) {

            this.progress =
                Math.max(
                    0,
                    Math.min(
                        100,
                        Number(value) || 0
                    )
                );

            if (
                status &&
                this.statusElement
            ) {

                this.statusText =
                    status;

                this.statusElement
                    .textContent =
                    status;

            }

            this.updateProgressUI();
        }


        updateProgressUI() {

            const value =
                Math.round(
                    this.displayProgress
                );

            if (
                this.percentElement
            ) {

                this.percentElement
                    .textContent =
                    `${value}%`;

            }

            if (
                this.barFill
            ) {

                this.barFill.style.width =
                    `${value}%`;

            }
        }


        /* =====================================================
           STATUS
        ====================================================== */

        setStatus(text) {

            if (!text) {
                return;
            }

            this.statusText =
                text;

            if (
                this.statusElement
            ) {

                this.statusElement
                    .textContent =
                    text;

            }
        }


        /* =====================================================
           COMPLETE
        ====================================================== */

        complete(callback = null) {

            if (!this.wrapper) {

                if (
                    typeof callback ===
                    "function"
                ) {

                    callback();

                }

                return;
            }

            this.progress = 100;

            this.displayProgress = 100;

            this.updateProgressUI();

            this.setStatus(
                "Creation complete."
            );

            setTimeout(
                () => {

                    if (
                        !this.wrapper
                    ) {
                        return;
                    }

                    this.wrapper
                        .classList
                        .add(
                            "complete"
                        );

                    setTimeout(
                        () => {

                            this.stop();

                            if (
                                typeof callback ===
                                "function"
                            ) {

                                callback();

                            }

                        },
                        700
                    );

                },
                350
            );
        }


        /* =====================================================
           ERROR
        ====================================================== */

        error(
            message =
                "Generation interrupted."
        ) {

            this.setStatus(
                message
            );

            if (
                this.percentElement
            ) {

                this.percentElement
                    .textContent =
                    "—";

            }
        }


        /* =====================================================
           STOP
        ====================================================== */

        stop(immediate = false) {

            this.running = false;

            if (this.raf) {

                cancelAnimationFrame(
                    this.raf
                );

                this.raf = null;
            }

            window.removeEventListener(
                "resize",
                this.resizeHandler
            );

            if (
                this.wrapper &&
                this.wrapper.parentNode
            ) {

                if (immediate) {

                    this.wrapper.remove();

                }

                else {

                    this.wrapper.remove();

                }

            }

            this.wrapper = null;
            this.canvas = null;
            this.ctx = null;
        }


        /* =====================================================
           UTIL
        ====================================================== */

        escapeHTML(value) {

            const element =
                document.createElement(
                    "div"
                );

            element.textContent =
                String(value);

            return element.innerHTML;
        }

    }


    /* =========================================================
       SINGLE SHARED INSTANCE
    ========================================================= */

    const animation =
        new LionexGenerationAnimation();


    window.LionexGeneration = {

        startImage(container) {

            animation.start({

                container,

                mode:
                    "image",

                status:
                    "Building your creation..."

            });

        },


        startVideo(container) {

            animation.start({

                container,

                mode:
                    "video",

                status:
                    "Directing your scene..."

            });

        },


        start(options) {

            animation.start(
                options
            );

        },


        progress(
            percent,
            status
        ) {

            animation.setProgress(
                percent,
                status
            );

        },


        status(text) {

            animation.setStatus(
                text
            );

        },


        complete(callback) {

            animation.complete(
                callback
            );

        },


        error(message) {

            animation.error(
                message
            );

        },


        stop() {

            animation.stop();

        }

    };

})();
