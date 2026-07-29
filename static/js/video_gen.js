"use strict";

/* =========================================================
   MYSTUDIO VIDEO DIRECTOR
   Frontend interaction controller

   Backend generation is intentionally NOT handled here yet.
========================================================= */

document.addEventListener("DOMContentLoaded", () => {

    /* =====================================================
       DOM REFERENCES
    ====================================================== */

    const videoPrompt =
        document.getElementById("videoPrompt");

    const videoCharacterCount =
        document.getElementById("videoCharacterCount");

    const enhancePromptButton =
        document.getElementById("enhancePromptButton");

    const randomPromptButton =
        document.getElementById("randomPromptButton");

    const clearPromptButton =
        document.getElementById("clearPromptButton");


    /* MODE */

    const videoModeButtons =
        document.querySelectorAll(".video-mode");

    const frameSection =
        document.getElementById("frameSection");


    /* FRAMES */

    const startFrameInput =
        document.getElementById("startFrameInput");

    const endFrameInput =
        document.getElementById("endFrameInput");

    const startFramePreview =
        document.getElementById("startFramePreview");

    const endFramePreview =
        document.getElementById("endFramePreview");


    /* SETTINGS */

    const videoModel =
        document.getElementById("videoModel");

    const videoDuration =
        document.getElementById("videoDuration");

    const videoAspectRatio =
        document.getElementById("videoAspectRatio");

    const videoSeed =
        document.getElementById("videoSeed");

    const promptAdherence =
        document.getElementById("promptAdherence");

    const negativePrompt =
        document.getElementById("negativePrompt");


    /* CAMERA */

    const cameraOptions =
        document.querySelectorAll(".camera-option");


    /* MOTION */

    const motionOptions =
        document.querySelectorAll(".motion-option");

    const motionValue =
        document.getElementById("motionValue");


    /* ADVANCED */

    const advancedToggle =
        document.getElementById("advancedToggle");

    const advancedContent =
        document.getElementById("advancedContent");


    /* GENERATION */

    const generateVideoButton =
        document.getElementById("generateVideoButton");

    const videoGenerationCost =
        document.getElementById("videoGenerationCost");


    /* OUTPUT */

    const videoOutputEmpty =
        document.getElementById("videoOutputEmpty");

    const videoOutputLoading =
        document.getElementById("videoOutputLoading");

    const videoOutputResult =
        document.getElementById("videoOutputResult");

    const videoOutputError =
        document.getElementById("videoOutputError");

    const videoLoadingTitle =
        document.getElementById("videoLoadingTitle");

    const videoLoadingMessage =
        document.getElementById("videoLoadingMessage");

    const videoProgressFill =
        document.getElementById("videoProgressFill");

    const videoProgressValue =
        document.getElementById("videoProgressValue");

    const generatedVideo =
        document.getElementById("generatedVideo");

    const videoQualityBadge =
        document.getElementById("videoQualityBadge");

    const videoErrorMessage =
        document.getElementById("videoErrorMessage");


    /* RESULT ACTIONS */

    const regenerateVideoButton =
        document.getElementById("regenerateVideoButton");

    const extendVideoButton =
        document.getElementById("extendVideoButton");

    const editVideoButton =
        document.getElementById("editVideoButton");

    const downloadVideoButton =
        document.getElementById("downloadVideoButton");

    const favoriteVideoButton =
        document.getElementById("favoriteVideoButton");

    const retryVideoButton =
        document.getElementById("retryVideoButton");


    /* =====================================================
       STATE
    ====================================================== */

    const state = {

        mode: "text",

        camera: "auto",

        motion: "natural",

        startFrame: null,

        endFrame: null,

        isGenerating: false

    };


    /* =====================================================
       PROMPT CHARACTER COUNTER
    ====================================================== */

    function updateCharacterCount() {

        if (!videoPrompt || !videoCharacterCount) {
            return;
        }

        const length =
            videoPrompt.value.length;

        videoCharacterCount.textContent =
            `${length} / 2000`;

    }


    if (videoPrompt) {

        videoPrompt.addEventListener(
            "input",
            updateCharacterCount
        );

        updateCharacterCount();

    }


    /* =====================================================
       MODE SWITCHING
    ====================================================== */

    function setGenerationMode(mode) {

        state.mode = mode;

        videoModeButtons.forEach(button => {

            const buttonMode =
                button.dataset.mode;

            button.classList.toggle(
                "active",
                buttonMode === mode
            );

        });


        if (frameSection) {

            frameSection.classList.toggle(
                "hidden",
                mode !== "image"
            );

        }


        if (videoPrompt) {

            if (mode === "text") {

                videoPrompt.placeholder =
                    "A cinematic tracking shot of a futuristic black supercar racing through rain-soaked Tokyo at midnight, neon reflections across the road...";

            }

            else {

                videoPrompt.placeholder =
                    "Describe how the image should move — camera movement, subject motion, atmosphere, pacing and cinematic direction...";

            }

        }

    }


    videoModeButtons.forEach(button => {

        button.addEventListener(
            "click",
            () => {

                setGenerationMode(
                    button.dataset.mode
                );

            }
        );

    });


    /* =====================================================
       FRAME PREVIEW
    ====================================================== */

    function handleFrameUpload(
        input,
        preview,
        frameType
    ) {

        if (!input || !preview) {
            return;
        }

        const file =
            input.files?.[0];

        if (!file) {
            return;
        }


        const allowedTypes = [

            "image/jpeg",
            "image/png",
            "image/webp"

        ];


        if (!allowedTypes.includes(file.type)) {

            alert(
                "Please upload a JPG, PNG or WebP image."
            );

            input.value = "";

            return;

        }


        const maxSize =
            15 * 1024 * 1024;


        if (file.size > maxSize) {

            alert(
                "Image must be smaller than 15 MB."
            );

            input.value = "";

            return;

        }


        const reader =
            new FileReader();


        reader.onload = event => {

            preview.src =
                event.target.result;

            preview.classList.remove(
                "hidden"
            );


            const placeholder =
                preview
                    .closest(".frame-upload")
                    ?.querySelector(
                        ".frame-placeholder"
                    );


            if (placeholder) {

                placeholder.classList.add(
                    "hidden"
                );

            }

        };


        reader.readAsDataURL(file);


        if (frameType === "start") {

            state.startFrame =
                file;

        }

        else {

            state.endFrame =
                file;

        }

    }


    if (startFrameInput) {

        startFrameInput.addEventListener(
            "change",
            () => {

                handleFrameUpload(

                    startFrameInput,

                    startFramePreview,

                    "start"

                );

            }
        );

    }


    if (endFrameInput) {

        endFrameInput.addEventListener(
            "change",
            () => {

                handleFrameUpload(

                    endFrameInput,

                    endFramePreview,

                    "end"

                );

            }
        );

    }


    /* =====================================================
       INSPIRE ME
    ====================================================== */

    const inspirationPrompts = [

        "A cinematic aerial shot flying through towering clouds above a futuristic city at sunrise, soft volumetric light, realistic atmosphere and smooth camera movement.",

        "A lone astronaut walking across a vast alien desert beneath two enormous moons, wind moving through the dust, slow cinematic tracking shot.",

        "A black futuristic supercar racing through rain-soaked Tokyo streets at midnight, neon reflections, low-angle tracking camera and realistic motion blur.",

        "A majestic snow leopard walking across a Himalayan ridge during golden hour, dramatic clouds, subtle wind and documentary-style cinematography.",

        "An ancient floating temple above a sea of clouds, waterfalls falling into the sky below, slow orbital camera movement and cinematic fantasy realism.",

        "A luxury perfume bottle emerging from black water in slow motion, dramatic studio lighting, macro cinematography and premium commercial aesthetics.",

        "A cyberpunk street market during heavy rain, crowds moving naturally beneath holographic signs, handheld cinematic camera and atmospheric reflections.",

        "A peaceful cabin beside a mountain lake at dawn, mist drifting across the water, subtle tree movement and a slow cinematic push-in."

    ];


    if (randomPromptButton) {

        randomPromptButton.addEventListener(
            "click",
            () => {

                if (!videoPrompt) {
                    return;
                }


                const randomIndex =
                    Math.floor(

                        Math.random() *

                        inspirationPrompts.length

                    );


                videoPrompt.value =
                    inspirationPrompts[
                        randomIndex
                    ];


                updateCharacterCount();


                videoPrompt.focus();

            }
        );

    }


    /* =====================================================
       CLEAR PROMPT
    ====================================================== */

    if (clearPromptButton) {

        clearPromptButton.addEventListener(
            "click",
            () => {

                if (!videoPrompt) {
                    return;
                }


                videoPrompt.value = "";

                updateCharacterCount();

                videoPrompt.focus();

            }
        );

    }


    /* =====================================================
       PROMPT ENHANCEMENT
       Temporary local frontend enhancement.
       Later this will call Lionex backend AI.
    ====================================================== */

    if (enhancePromptButton) {

        enhancePromptButton.addEventListener(
            "click",
            () => {

                if (!videoPrompt) {
                    return;
                }


                const prompt =
                    videoPrompt.value.trim();


                if (!prompt) {

                    videoPrompt.focus();

                    return;

                }


                const additions = [];


                if (
                    !/cinematic/i.test(prompt)
                ) {

                    additions.push(
                        "cinematic composition"
                    );

                }


                if (
                    !/lighting|light/i.test(prompt)
                ) {

                    additions.push(
                        "natural cinematic lighting"
                    );

                }


                if (
                    !/camera|shot|tracking|orbit|pan/i.test(
                        prompt
                    )
                ) {

                    additions.push(
                        "smooth purposeful camera movement"
                    );

                }


                if (
                    !/detail|realistic|photoreal/i.test(
                        prompt
                    )
                ) {

                    additions.push(
                        "highly detailed realistic visuals"
                    );

                }


                if (additions.length === 0) {

                    return;

                }


                const enhanced =
                    `${prompt.replace(/[.,\s]+$/, "")}, ${additions.join(", ")}.`;


                videoPrompt.value =
                    enhanced.slice(
                        0,
                        2000
                    );


                updateCharacterCount();

            }
        );

    }


    /* =====================================================
       CAMERA SELECTION
    ====================================================== */

    cameraOptions.forEach(button => {

        button.addEventListener(
            "click",
            () => {

                cameraOptions.forEach(
                    item => {

                        item.classList.remove(
                            "active"
                        );

                    }
                );


                button.classList.add(
                    "active"
                );


                state.camera =
                    button.dataset.camera ||
                    "auto";

            }
        );

    });


    /* =====================================================
       MOTION SELECTION
    ====================================================== */

    function formatMotionLabel(value) {

        if (!value) {
            return "Natural";
        }


        return (

            value.charAt(0).toUpperCase() +

            value.slice(1)

        );

    }


    motionOptions.forEach(button => {

        button.addEventListener(
            "click",
            () => {

                motionOptions.forEach(
                    item => {

                        item.classList.remove(
                            "active"
                        );

                    }
                );


                button.classList.add(
                    "active"
                );


                state.motion =
                    button.dataset.motion ||
                    "natural";


                if (motionValue) {

                    motionValue.textContent =
                        formatMotionLabel(
                            state.motion
                        );

                }

            }
        );

    });


    /* =====================================================
       ADVANCED CONTROLS
    ====================================================== */

    if (
        advancedToggle &&
        advancedContent
    ) {

        advancedToggle.addEventListener(
            "click",
            () => {

                const isHidden =
                    advancedContent.classList.contains(
                        "hidden"
                    );


                advancedContent.classList.toggle(
                    "hidden"
                );


                advancedToggle.classList.toggle(
                    "open",
                    isHidden
                );

            }
        );

    }


    /* =====================================================
       GENERATION COST PREVIEW

       Placeholder UI logic only.
       Real credit pricing MUST come from backend later.
    ====================================================== */

    function updateGenerationCost() {

        if (!videoGenerationCost) {
            return;
        }


        const duration =
            Number(
                videoDuration?.value || 5
            );


        const estimate =
            duration >= 10
                ? "Higher credit usage"
                : "Standard credit usage";


        videoGenerationCost.innerHTML = `

            <i class="fa-solid fa-bolt"></i>

            ${estimate}

        `;

    }


    if (videoDuration) {

        videoDuration.addEventListener(
            "change",
            updateGenerationCost
        );

    }


    updateGenerationCost();


    /* =====================================================
       OUTPUT STATE MANAGEMENT
    ====================================================== */

    function hideAllOutputStates() {

        [

            videoOutputEmpty,

            videoOutputLoading,

            videoOutputResult,

            videoOutputError

        ].forEach(element => {

            if (element) {

                element.classList.add(
                    "hidden"
                );

            }

        });

    }


    function showEmptyState() {

        hideAllOutputStates();


        videoOutputEmpty
            ?.classList.remove(
                "hidden"
            );

    }


function showLoadingState() {

    hideAllOutputStates();

    videoOutputLoading?.classList.remove("hidden");

    if (
        window.LionexGeneration &&
        typeof window.LionexGeneration.startVideo === "function"
    ) {
        try {
            window.LionexGeneration.startVideo(".output-panel");
        } catch (error) {
            console.error("Unable to start video generation animation:", error);
        }
    }
}

    function showResultState() {
    
        window.LionexGeneration?.stop?.();

        hideAllOutputStates();


        videoOutputResult
            ?.classList.remove(
                "hidden"
            );

    }


    function showErrorState(message) {
    
        window.LionexGeneration?.stop?.();
          
        hideAllOutputStates();


        if (videoErrorMessage) {

            videoErrorMessage.textContent =
                message ||
                "Something went wrong while generating your video.";

        }


        videoOutputError
            ?.classList.remove(
                "hidden"
            );

    }


    /* =====================================================
       VALIDATION
    ====================================================== */

    function validateGeneration() {

        const prompt =
            videoPrompt?.value.trim() ||
            "";


        if (!prompt) {

            return {

                valid: false,

                message:
                    "Describe the video you want to create."

            };

        }


        if (
            state.mode === "image" &&
            !state.startFrame
        ) {

            return {

                valid: false,

                message:
                    "Add a start frame for Image to Video."

            };

        }


        return {

            valid: true

        };

    }


    /* =====================================================
       BUILD GENERATION PAYLOAD

       This object will later be sent to our Flask backend.
       Never send Runway credentials from this JS file.
    ====================================================== */

    function buildGenerationPayload() {

        return {

            mode:
                state.mode,

            prompt:
                videoPrompt?.value.trim() ||
                "",

            model:
                videoModel?.value ||
                "auto",

            duration:
                Number(
                    videoDuration?.value ||
                    5
                ),

            aspect_ratio:
                videoAspectRatio?.value ||
                "16:9",

            camera:
                state.camera,

            motion:
                state.motion,

            seed:
                videoSeed?.value
                    ? Number(
                        videoSeed.value
                    )
                    : null,

            prompt_adherence:
                promptAdherence?.value ||
                "balanced",

            negative_prompt:
                negativePrompt?.value.trim() ||
                ""

        };

    }


    /* =====================================================
       GENERATE BUTTON

       Backend integration comes next.
       For now this validates and proves the UI state works.
    ====================================================== */

    if (generateVideoButton) {

        generateVideoButton.addEventListener(
            "click",
            () => {

                if (state.isGenerating) {
                    return;
                }


                const validation =
                    validateGeneration();


                if (!validation.valid) {

                    showErrorState(
                        validation.message
                    );

                    return;

                }


                const payload =
                    buildGenerationPayload();


                console.log(
                    "MyStudio video generation payload:",
                    payload
                );


                showLoadingState();


                if (videoLoadingTitle) {

                    videoLoadingTitle.textContent =
                        "Ready for generation";

                }


                if (videoLoadingMessage) {

                    videoLoadingMessage.textContent =
                        "The Video Director interface is working. Backend generation will be connected next.";

                }


                if (videoProgressFill) {

                    videoProgressFill.style.width =
                        "0%";

                }


                if (videoProgressValue) {

                    videoProgressValue.textContent =
                        "Ready";

                }

            }
        );

    }


/* =====================================================
   UI LOCK / UNLOCK
===================================================== */

function lockGenerationUI() {

    state.isGenerating = true;

    generateVideoButton.disabled = true;

    generateVideoButton.classList.add("loading");

    videoPrompt.disabled = true;

    document
        .querySelectorAll("select, textarea, input, button")
        .forEach(element => {

            if (element.id !== "generateVideoButton") {

                element.disabled = true;

            }

        });

}

function unlockGenerationUI() {

    state.isGenerating = false;

    generateVideoButton.disabled = false;

    generateVideoButton.classList.remove("loading");

    videoPrompt.disabled = false;

    document
        .querySelectorAll("select, textarea, input, button")
        .forEach(element => {

            element.disabled = false;

        });

}

    /* =====================================================
       RETRY
    ====================================================== */

    if (retryVideoButton) {

        retryVideoButton.addEventListener(
            "click",
            () => {

                showEmptyState();

                videoPrompt?.focus();

            }
        );

    }


    /* =====================================================
       REGENERATE
    ====================================================== */

    if (regenerateVideoButton) {

        regenerateVideoButton.addEventListener(
            "click",
            () => {

                generateVideoButton?.click();

            }
        );

    }


    /* =====================================================
       EDIT
    ====================================================== */

    if (editVideoButton) {

        editVideoButton.addEventListener(
            "click",
            () => {

                document
                    .querySelector(
                        ".video-creation-panel"
                    )
                    ?.scrollIntoView({

                        behavior:
                            "smooth",

                        block:
                            "start"

                    });


                videoPrompt?.focus();

            }
        );

    }


    /* =====================================================
       DOWNLOAD

       Works once generatedVideo.src is supplied by backend.
    ====================================================== */

    if (downloadVideoButton) {

        downloadVideoButton.addEventListener(
            "click",
            () => {

                const source =
                    generatedVideo?.currentSrc ||
                    generatedVideo?.src;


                if (!source) {

                    showErrorState(
                        "No generated video is available to download yet."
                    );

                    return;

                }


                const anchor =
                    document.createElement(
                        "a"
                    );


                anchor.href =
                    source;

                anchor.download =
                    `mystudio-video-${Date.now()}.mp4`;


                document.body.appendChild(
                    anchor
                );


                anchor.click();

                anchor.remove();

            }
        );

    }


    /* =====================================================
       FAVORITE
    ====================================================== */

    if (favoriteVideoButton) {

        favoriteVideoButton.addEventListener(
            "click",
            () => {

                const icon =
                    favoriteVideoButton.querySelector(
                        "i"
                    );


                if (!icon) {
                    return;
                }


                const active =
                    favoriteVideoButton.classList.toggle(
                        "active"
                    );


                icon.classList.toggle(
                    "fa-regular",
                    !active
                );


                icon.classList.toggle(
                    "fa-solid",
                    active
                );

            }
        );

    }


    /* =====================================================
       EXTEND PLACEHOLDER

       Real extension requires backend/provider support.
    ====================================================== */

    if (extendVideoButton) {

        extendVideoButton.addEventListener(
            "click",
            () => {

                console.log(
                    "Video extension will be connected to backend."
                );

            }
        );

    }


    /* =====================================================
       PUBLIC HELPER FOR BACKEND INTEGRATION

       Later video generation polling can call:

       window.MyStudioVideo.showProgress(...)
       window.MyStudioVideo.showResult(...)
       window.MyStudioVideo.showError(...)
    ====================================================== */

    window.MyStudioVideo = {

        getState() {

            return {

                ...state,

                payload:
                    buildGenerationPayload()

            };

        },


        showProgress(
            percent,
            title,
            message
        ) {

            showLoadingState();


            const safePercent =
                Math.max(
                    0,
                    Math.min(
                        100,
                        Number(percent) || 0
                    )
                );


            if (videoProgressFill) {

                videoProgressFill.style.width =
                    `${safePercent}%`;

            }


            if (videoProgressValue) {

                videoProgressValue.textContent =
                    `${Math.round(safePercent)}%`;

            }


            if (
                title &&
                videoLoadingTitle
            ) {

                videoLoadingTitle.textContent =
                    title;

            }


            if (
                message &&
                videoLoadingMessage
            ) {

                videoLoadingMessage.textContent =
                    message;

            }

        },


        showResult(
            videoUrl,
            quality = "HD"
        ) {

            if (!videoUrl) {

                showErrorState(
                    "The generation completed but no video URL was returned."
                );

                return;

            }


            if (generatedVideo) {

                generatedVideo.src =
                    videoUrl;

                generatedVideo.load();

            }


            if (videoQualityBadge) {

                videoQualityBadge.textContent =
                    quality;

            }


            state.isGenerating =
                false;


            showResultState();

        },


        showError(message) {

            state.isGenerating =
                false;

            showErrorState(
                message
            );

        },


        setGenerating(value) {

            state.isGenerating =
                Boolean(value);

        }

    };


    /* =====================================================
       INITIALIZE
    ====================================================== */

    setGenerationMode(
        "text"
    );

    showEmptyState();

});
