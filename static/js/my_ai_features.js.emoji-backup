(() => {
    "use strict";

    const prefersReducedMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)"
    ).matches;

    const canvases = [
        ["imageGenCanvas", drawBeach],
        ["videoGenCanvas", drawMountains],
        ["conversationCanvas", drawAI],
        ["creatorCanvas", drawCreator]
    ];

    const states = new Map();

    function setupCanvas(canvas) {
        const ctx = canvas.getContext("2d");
        const state = {
            canvas,
            ctx,
            w: 0,
            h: 0,
            dpr: Math.min(window.devicePixelRatio || 1, 2),
            t: Math.random() * 100,
            visible: true
        };

        states.set(canvas, state);

        const resize = () => {
            const rect = canvas.getBoundingClientRect();

            state.w = Math.max(1, rect.width);
            state.h = Math.max(1, rect.height);

            canvas.width = Math.floor(state.w * state.dpr);
            canvas.height = Math.floor(state.h * state.dpr);

            ctx.setTransform(
                state.dpr,
                0,
                0,
                state.dpr,
                0,
                0
            );
        };

        resize();

        new ResizeObserver(resize).observe(canvas);

        return state;
    }

    function roundedRect(ctx, x, y, w, h, r) {
        const radius = Math.min(r, w / 2, h / 2);

        ctx.beginPath();
        ctx.roundRect(x, y, w, h, radius);
    }

    function glow(ctx, x, y, radius, color, alpha = 1) {
        const g = ctx.createRadialGradient(
            x, y, 0,
            x, y, radius
        );

        g.addColorStop(0, `${color}${Math.floor(alpha * 255).toString(16).padStart(2, "0")}`);
        g.addColorStop(1, `${color}00`);

        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.arc(x, y, radius, 0, Math.PI * 2);
        ctx.fill();
    }

    function particles(ctx, w, h, t, count, mode = "normal") {
        for (let i = 0; i < count; i++) {
            const seed = i * 91.713;

            let x = ((seed * 17.31) % w);
            let y = ((seed * 7.91) % h);

            if (mode === "rise") {
                y = (y - t * (8 + (i % 4) * 2)) % h;
                if (y < 0) y += h;
            }

            const pulse = 0.35 + 0.65 *
                Math.sin(t * 0.035 + seed) ** 2;

            ctx.fillStyle = `rgba(255,255,255,${0.08 * pulse})`;

            ctx.beginPath();
            ctx.arc(
                x,
                y,
                0.7 + (i % 3) * 0.4,
                0,
                Math.PI * 2
            );
            ctx.fill();
        }
    }

    /* =========================================================
       IMAGE GENERATION — CINEMATIC BEACH
    ========================================================= */

    function drawBeach(s) {
        const { ctx, w, h, t } = s;

        ctx.clearRect(0, 0, w, h);

        const sky = ctx.createLinearGradient(0, 0, 0, h);
        sky.addColorStop(0, "#070b1a");
        sky.addColorStop(0.45, "#241b39");
        sky.addColorStop(0.72, "#a45c55");
        sky.addColorStop(1, "#f0a66d");

        ctx.fillStyle = sky;
        ctx.fillRect(0, 0, w, h);

        const sunX = w * 0.72;
        const sunY = h * 0.39;

        glow(ctx, sunX, sunY, h * 0.34, "#ffd9a6", 0.18);

        ctx.fillStyle = "#ffdca3";
        ctx.beginPath();
        ctx.arc(sunX, sunY, Math.min(w, h) * 0.075, 0, Math.PI * 2);
        ctx.fill();

        /* clouds */
        for (let i = 0; i < 5; i++) {
            const x =
                ((i * 170 + t * (0.15 + i * 0.02)) % (w + 220)) - 110;

            const y = h * (0.18 + (i % 3) * 0.08);

            ctx.fillStyle = "rgba(255,220,210,.07)";

            ctx.beginPath();
            ctx.ellipse(x, y, 70, 15, 0, 0, Math.PI * 2);
            ctx.ellipse(x + 35, y - 8, 55, 18, 0, 0, Math.PI * 2);
            ctx.fill();
        }

        /* ocean */
        const oceanY = h * 0.58;

        const ocean = ctx.createLinearGradient(
            0, oceanY, 0, h
        );

        ocean.addColorStop(0, "#18344b");
        ocean.addColorStop(1, "#050d17");

        ctx.fillStyle = ocean;
        ctx.fillRect(0, oceanY, w, h);

        /* moving waves */
        for (let row = 0; row < 14; row++) {
            const y = oceanY + row * (h * 0.035);

            ctx.beginPath();

            for (let x = -20; x <= w + 20; x += 12) {
                const wave =
                    Math.sin(x * 0.025 + t * 0.025 + row) *
                    (1.5 + row * 0.35);

                if (x === -20)
                    ctx.moveTo(x, y + wave);
                else
                    ctx.lineTo(x, y + wave);
            }

            ctx.strokeStyle =
                `rgba(180,220,235,${0.10 - row * 0.004})`;

            ctx.lineWidth = 1;
            ctx.stroke();
        }

        /* beach */
        ctx.fillStyle = "#bd795f";
        ctx.beginPath();
        ctx.moveTo(0, h * 0.78);
        ctx.quadraticCurveTo(
            w * 0.5,
            h * 0.69,
            w,
            h * 0.77
        );
        ctx.lineTo(w, h);
        ctx.lineTo(0, h);
        ctx.closePath();
        ctx.fill();

        /* generation particles */
        particles(ctx, w, h, t, 35, "rise");

        /* subtle generation frame */
        ctx.strokeStyle = "rgba(255,255,255,.12)";
        ctx.lineWidth = 1;
        roundedRect(ctx, 16, 16, w - 32, h - 32, 18);
        ctx.stroke();

        ctx.fillStyle = "rgba(255,255,255,.65)";
        ctx.font = "10px Inter, sans-serif";
        ctx.fillText("GENERATING VISUAL", 28, 35);

        const pulse = 0.55 + Math.sin(t * 0.08) * 0.25;

        ctx.fillStyle = `rgba(255,255,255,${pulse})`;
        ctx.beginPath();
        ctx.arc(w - 30, 31, 3, 0, Math.PI * 2);
        ctx.fill();
    }

    /* =========================================================
       VIDEO GENERATION — CINEMATIC MOUNTAINS
    ========================================================= */

    function drawMountains(s) {
        const { ctx, w, h, t } = s;

        ctx.clearRect(0, 0, w, h);

        const sky = ctx.createLinearGradient(0, 0, 0, h);
        sky.addColorStop(0, "#050914");
        sky.addColorStop(0.5, "#15283d");
        sky.addColorStop(1, "#070b12");

        ctx.fillStyle = sky;
        ctx.fillRect(0, 0, w, h);

        /* moon / sun */
        const sx = w * 0.78;
        const sy = h * 0.25;

        glow(ctx, sx, sy, h * 0.3, "#b8d7ff", 0.13);

        ctx.fillStyle = "#d9e9ff";
        ctx.beginPath();
        ctx.arc(sx, sy, 18, 0, Math.PI * 2);
        ctx.fill();

        function mountain(offset, base, height, color) {
            ctx.beginPath();

            ctx.moveTo(-50, h);

            for (let x = -50; x <= w + 50; x += 70) {
                const peak =
                    Math.sin(x * 0.018 + offset) * height * 0.22 +
                    Math.sin(x * 0.041 + offset * 2) * height * 0.12;

                ctx.lineTo(
                    x,
                    base - height - peak
                );

                ctx.lineTo(
                    x + 55,
                    base
                );
            }

            ctx.lineTo(w + 50, h);
            ctx.closePath();

            ctx.fillStyle = color;
            ctx.fill();
        }

        mountain(0, h * 0.72, h * 0.28, "#152a3b");
        mountain(1.7, h * 0.82, h * 0.34, "#0e1d2b");
        mountain(3.4, h * 0.9, h * 0.26, "#08121c");

        /* moving fog */
        for (let i = 0; i < 7; i++) {
            const x =
                ((i * 180 + t * (0.12 + i * 0.025)) %
                    (w + 260)) - 130;

            const y = h * (0.57 + i * 0.045);

            ctx.fillStyle = "rgba(190,220,235,.035)";

            ctx.beginPath();
            ctx.ellipse(
                x,
                y,
                150,
                18 + i * 2,
                0,
                0,
                Math.PI * 2
            );
            ctx.fill();
        }

        particles(ctx, w, h, t, 20);

        /* video generation HUD */
        ctx.strokeStyle = "rgba(255,255,255,.11)";
        ctx.lineWidth = 1;

        roundedRect(ctx, 16, 16, w - 32, h - 32, 18);
        ctx.stroke();

        ctx.fillStyle = "rgba(255,255,255,.68)";
        ctx.font = "10px Inter, sans-serif";
        ctx.fillText("GENERATING MOTION", 28, 35);

        /* timeline */
        const barY = h - 25;

        ctx.fillStyle = "rgba(255,255,255,.10)";
        ctx.fillRect(28, barY, w - 56, 2);

        const progress =
            ((Math.sin(t * 0.012) + 1) / 2);

        ctx.fillStyle = "rgba(255,255,255,.65)";
        ctx.fillRect(
            28,
            barY,
            (w - 56) * progress,
            2
        );
    }

    /* =========================================================
       AI CONVERSATION — NEURAL ENTITIES
       ========================================================= */

    function drawAI(s) {
        const { ctx, w, h, t } = s;

        ctx.clearRect(0, 0, w, h);

        const bg = ctx.createRadialGradient(
            w / 2,
            h / 2,
            0,
            w / 2,
            h / 2,
            w * 0.7
        );

        bg.addColorStop(0, "#171b2e");
        bg.addColorStop(1, "#05060b");

        ctx.fillStyle = bg;
        ctx.fillRect(0, 0, w, h);

        const left = {
            x: w * 0.29,
            y: h * 0.50
        };

        const right = {
            x: w * 0.71,
            y: h * 0.50
        };

        /* communication beam */
        const beam = ctx.createLinearGradient(
            left.x,
            0,
            right.x,
            0
        );

        beam.addColorStop(0, "rgba(150,170,255,0)");
        beam.addColorStop(.5, "rgba(190,200,255,.20)");
        beam.addColorStop(1, "rgba(150,170,255,0)");

        ctx.strokeStyle = beam;
        ctx.lineWidth = 2;

        ctx.beginPath();
        ctx.moveTo(left.x, left.y);
        ctx.lineTo(right.x, right.y);
        ctx.stroke();

        function node(entity, phase) {
            const pulse =
                1 + Math.sin(t * 0.07 + phase) * 0.08;

            glow(
                ctx,
                entity.x,
                entity.y,
                70 * pulse,
                "#aebcff",
                .12
            );

            ctx.strokeStyle = "rgba(215,225,255,.65)";
            ctx.lineWidth = 1.5;

            ctx.beginPath();
            ctx.arc(
                entity.x,
                entity.y,
                25 * pulse,
                0,
                Math.PI * 2
            );
            ctx.stroke();

            ctx.beginPath();
            ctx.arc(
                entity.x,
                entity.y,
                12 * pulse,
                0,
                Math.PI * 2
            );
            ctx.stroke();

            ctx.fillStyle = "#edf2ff";
            ctx.beginPath();
            ctx.arc(
                entity.x,
                entity.y,
                4,
                0,
                Math.PI * 2
            );
            ctx.fill();

            /* orbit */
            ctx.save();
            ctx.translate(entity.x, entity.y);
            ctx.rotate(t * .01 + phase);

            ctx.strokeStyle = "rgba(190,205,255,.20)";
            ctx.beginPath();
            ctx.ellipse(0, 0, 44, 15, 0, 0, Math.PI * 2);
            ctx.stroke();

            ctx.restore();
        }

        node(left, 0);
        node(right, Math.PI);

        /* traveling information packets */
        for (let i = 0; i < 7; i++) {
            const p =
                ((t * 0.006 + i / 7) % 1);

            const x =
                left.x + (right.x - left.x) * p;

            const y =
                left.y +
                Math.sin(p * Math.PI * 4 + t * .025) *
                8;

            ctx.fillStyle = "rgba(225,232,255,.8)";
            ctx.beginPath();
            ctx.arc(x, y, 2, 0, Math.PI * 2);
            ctx.fill();
        }

        /* waveform */
        ctx.beginPath();

        for (let x = 0; x < w; x += 4) {
            const y =
                h * .79 +
                Math.sin(x * .055 + t * .045) *
                4 *
                Math.sin(x / w * Math.PI);

            if (x === 0)
                ctx.moveTo(x, y);
            else
                ctx.lineTo(x, y);
        }

        ctx.strokeStyle = "rgba(215,225,255,.35)";
        ctx.lineWidth = 1;
        ctx.stroke();

        ctx.fillStyle = "rgba(255,255,255,.65)";
        ctx.font = "10px Inter, sans-serif";
        ctx.fillText("NEURAL EXCHANGE", 28, 35);

        ctx.strokeStyle = "rgba(255,255,255,.10)";
        roundedRect(ctx, 16, 16, w - 32, h - 32, 18);
        ctx.stroke();
    }

    /* =========================================================
       CREATOR — FUTURISTIC RECORDING SYSTEM
       ========================================================= */

    function drawCreator(s) {
        const { ctx, w, h, t } = s;

        ctx.clearRect(0, 0, w, h);

        const bg = ctx.createLinearGradient(
            0, 0,
            w, h
        );

        bg.addColorStop(0, "#08090e");
        bg.addColorStop(.5, "#171923");
        bg.addColorStop(1, "#05060a");

        ctx.fillStyle = bg;
        ctx.fillRect(0, 0, w, h);

        const cx = w * .5;
        const cy = h * .43;

        /* cinematic light */
        glow(ctx, cx, cy, 150, "#d9e2ff", .08);

        /* camera body */
        const camW = w * .34;
        const camH = h * .25;

        ctx.fillStyle = "#11131a";
        roundedRect(
            ctx,
            cx - camW / 2,
            cy - camH / 2,
            camW,
            camH,
            14
        );
        ctx.fill();

        ctx.strokeStyle = "rgba(255,255,255,.18)";
        ctx.lineWidth = 1;
        ctx.stroke();

        /* lens */
        const lensX = cx + camW * .12;

        glow(ctx, lensX, cy, 62, "#aabfff", .12);

        ctx.strokeStyle = "rgba(230,235,255,.55)";

        for (let r = 35; r >= 15; r -= 7) {
            ctx.beginPath();
            ctx.arc(lensX, cy, r, 0, Math.PI * 2);
            ctx.stroke();
        }

        ctx.fillStyle = "#05060a";
        ctx.beginPath();
        ctx.arc(lensX, cy, 10, 0, Math.PI * 2);
        ctx.fill();

        /* focus brackets */
        const box = 72 + Math.sin(t * .04) * 5;

        ctx.strokeStyle = "rgba(255,255,255,.35)";
        ctx.lineWidth = 1;

        const bx = cx - box / 2;
        const by = cy - box / 2;
        const corner = 12;

        ctx.beginPath();

        ctx.moveTo(bx, by + corner);
        ctx.lineTo(bx, by);
        ctx.lineTo(bx + corner, by);

        ctx.moveTo(bx + box - corner, by);
        ctx.lineTo(bx + box, by);
        ctx.lineTo(bx + box, by + corner);

        ctx.moveTo(bx, by + box - corner);
        ctx.lineTo(bx, by + box);
        ctx.lineTo(bx + corner, by + box);

        ctx.moveTo(bx + box - corner, by + box);
        ctx.lineTo(bx + box, by + box);
        ctx.lineTo(bx + box, by + box - corner);

        ctx.stroke();

        /* floating creation particles */
        particles(ctx, w, h, t, 30, "rise");

        /* REC */
        const recPulse =
            0.55 + Math.sin(t * .09) * .35;

        ctx.fillStyle =
            `rgba(255,255,255,${recPulse})`;

        ctx.beginPath();
        ctx.arc(27, 30, 4, 0, Math.PI * 2);
        ctx.fill();

        ctx.fillStyle = "rgba(255,255,255,.65)";
        ctx.font = "10px Inter, sans-serif";
        ctx.fillText("RECORDING", 38, 34);

        /* timeline */
        const timelineY = h * .83;

        ctx.fillStyle = "rgba(255,255,255,.08)";
        roundedRect(
            ctx,
            25,
            timelineY,
            w - 50,
            28,
            8
        );
        ctx.fill();

        for (let i = 0; i < 13; i++) {
            const x =
                35 + i * ((w - 70) / 12);

            const height =
                4 + Math.abs(
                    Math.sin(i * 2.3 + t * .03)
                ) * 9;

            ctx.fillStyle = "rgba(255,255,255,.25)";
            ctx.fillRect(
                x,
                timelineY + 14 - height / 2,
                3,
                height
            );
        }

        ctx.strokeStyle = "rgba(255,255,255,.10)";
        roundedRect(ctx, 16, 16, w - 32, h - 32, 18);
        ctx.stroke();
    }

    /* =========================================================
       LOOP
    ========================================================= */

    function animate() {
        states.forEach((state, canvas) => {
            if (!state.visible)
                return;

            state.t += prefersReducedMotion ? 0.15 : 1;

            const fn =
                canvas.dataset.animation === "beach"
                    ? drawBeach
                    : canvas.dataset.animation === "mountains"
                    ? drawMountains
                    : canvas.dataset.animation === "ai"
                    ? drawAI
                    : drawCreator;

            fn(state);
        });

        requestAnimationFrame(animate);
    }

    /* initialize */
    canvases.forEach(([id]) => {
        const canvas = document.getElementById(id);

        if (!canvas)
            return;

        const state = setupCanvas(canvas);

        const animation =
            canvas.dataset.animation;

        state.visible = true;

        canvas._lionexState = state;
    });

    /* visibility optimization */
    const observer = new IntersectionObserver(
        entries => {
            entries.forEach(entry => {
                const state =
                    entry.target._lionexState;

                if (state)
                    state.visible = entry.isIntersecting;
            });
        },
        { threshold: 0.05 }
    );

    canvases.forEach(([id]) => {
        const canvas = document.getElementById(id);

        if (canvas)
            observer.observe(canvas);
    });

    animate();
})();
