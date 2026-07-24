"use strict";

/* =========================================================
   MYSTUDIO IMAGE GENERATION
   Frontend Controller
========================================================= */

document.addEventListener("DOMContentLoaded", () => {

    /* =====================================================
       DOM HELPERS
    ====================================================== */

    const $ = id => document.getElementById(id);

    const promptInput =
        $("imagePrompt") ||
        $("promptInput") ||
        document.querySelector(
            ".prompt-textarea textarea, textarea[name='prompt']"
        );

    const generateButton =
        $("generateImageButton") ||
        $("generateButton") ||
        document.querySelector(
            ".generate-button"
        );

    const randomPromptButton =
        $("randomPromptButton");

    const clearPromptButton =
        $("clearPromptButton");

    const enhancePromptButton =
        $("enhancePromptButton");

    const characterCount =
        $("imageCharacterCount") ||
        $("characterCount");


    /* SETTINGS */

    const modelSelect =
        $("imageModel") ||
        $("modelSelect");

    const aspectRatioSelect =
        $("imageAspectRatio") ||
        $("aspectRatio");

    const qualitySelect =
        $("imageQuality") ||
        $("qualitySelect");

    const styleSelect =
        $("imageStyle") ||
        $("styleSelect");

    const negativePrompt =
        $("negativePrompt");

    const seedInput =
        $("imageSeed") ||
        $("seedInput");


    /* OUTPUT STATES */

    const emptyState =
        $("imageOutputEmpty") ||
        document.querySelector(
            ".output-empty"
        );

    const loadingState =
        $("imageOutputLoading") ||
        document.querySelector(
            ".generation-loading"
        );

    const resultState =
        $("imageOutputResult") ||
        document.querySelector(
            ".generation-result"
        );

    const errorState =
        $("imageOutputError") ||
        document.querySelector(
            ".generation-error"
        );


    /* GENERATED IMAGE */

    const generatedImage =
        $("generatedImage");

    const loadingTitle =
        $("imageLoadingTitle");

    const loadingMessage =
        $("imageLoadingMessage");

    const progressFill =
        $("imageProgressFill");

    const progressValue =
        $("imageProgressValue");

    const errorMessage =
        $("imageErrorMessage");


    /* ACTIONS */

    const regenerateButton =
        $("regenerateImageButton");

    const enhance2KButton =
        $("enhance2KButton") ||
        $("enhanceButton");

    const downloadButton =
        $("downloadImageButton");

    const favoriteButton =
        $("favoriteImageButton");

    const animateButton =
        $("animateImageButton");

    const retryButton =
        $("retryImageButton");


    /* =====================================================
       STATE
    ====================================================== */

    const state = {

        isGenerating: false,

        currentJobId: null,

        currentOutputId: null,

        currentImageUrl: null,

        currentQuality: "1K",

        favorited: false

    };


    /* =====================================================
       PROMPT COUNTER
    ====================================================== */

    function updateCharacterCount() {

        if (
            !promptInput ||
            !characterCount
        ) {
            return;
        }

        const length =
            promptInput.value.length;

        characterCount.textContent =
            `${length} / 2000`;

    }


    if (promptInput) {

        promptInput.addEventListener(
            "input",
            updateCharacterCount
        );

        updateCharacterCount();

    }


    /* =====================================================
       RANDOM PROMPTS
    ====================================================== */

    const inspirationPrompts = [

        "A futuristic luxury city floating above the clouds at golden hour, cinematic architecture, volumetric sunlight, photorealistic details and atmospheric depth.",

        "A black hypercar parked beneath neon lights on a rain-soaked Tokyo street at midnight, cinematic reflections, premium automotive photography.",

        "A majestic snow leopard standing on a Himalayan ridge during sunrise, dramatic clouds, detailed fur, cinematic wildlife photography.",

        "A futuristic astronaut overlooking an enormous alien valley beneath two moons, cinematic science fiction realism, atmospheric haze and epic scale.",

        "A premium perfume bottle suspended above reflective black water, dramatic studio lighting, luxury commercial photography and ultra-detailed glass.",

        "An ancient Indian palace transformed into a futuristic architectural masterpiece, cinematic sunset, intricate details, photorealistic materials.",

        "A mysterious forest illuminated by thousands of floating lights, atmospheric fog, cinematic fantasy realism and extraordinary environmental detail.",

        "A minimalist futuristic penthouse overlooking a megacity at night, floor-to-ceiling windows, premium interior photography and realistic lighting."

    ];


    if (randomPromptButton) {

        randomPromptButton.addEventListener(
            "click",
            () => {

                if (!promptInput) {
                    return;
                }

                const index =
                    Math.floor(
                        Math.random() *
                        inspirationPrompts.length
                    );

                promptInput.value =
                    inspirationPrompts[index];

                updateCharacterCount();

                promptInput.focus();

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

                if (!promptInput) {
                    return;
                }

                promptInput.value = "";

                updateCharacterCount();

                promptInput.focus();

            }
        );

    }


    /* =====================================================
       LOCAL PROMPT ENHANCEMENT

       Temporary frontend helper.
       Later move intelligent enhancement to Flask/AI backend.
    ====================================================== */

    if (enhancePromptButton) {

        enhancePromptButton.addEventListener(
            "click",
            () => {

                if (!promptInput) {
                    return;
                }

                const prompt =
                    promptInput.value.trim();

                if (!prompt) {

                    promptInput.focus();

                    return;

                }

                const additions = [];


                if (
                    !/cinematic|composition/i.test(
                        prompt
                    )
                ) {

                    additions.push(
                        "cinematic composition"
                    );

                }


                if (
                    !/lighting|light/i.test(
                        prompt
                    )
                ) {

                    additions.push(
                        "professional lighting"
                    );

                }


                if (
                    !/detail|detailed/i.test(
                        prompt
                    )
                ) {

                    additions.push(
                        "highly detailed"
                    );

                }


                if (
                    !/realistic|photoreal/i.test(
                        prompt
                    )
                ) {

                    additions.push(
                        "photorealistic visual quality"
                    );

                }


                if (additions.length) {

                    promptInput.value =

                        `${prompt.replace(/[.,\s]+$/, "")}, ` +

                        `${additions.join(", ")}.`;

                }

                promptInput.value =
                    promptInput.value.slice(
                        0,
                        2000
                    );

                updateCharacterCount();

            }
        );

    }


    /* =====================================================
       OUTPUT STATE MANAGER
    ====================================================== */

    function hideAllStates() {

        [

            emptyState,

            loadingState,

            resultState,

            errorState

        ].forEach(element => {

            if (element) {

                element.classList.add(
                    "hidden"
                );

            }

        });

    }


    function showEmpty() {

        hideAllStates();

        emptyState?.classList.remove(
            "hidden"
        );

    }


function showLoading() {

    hideAllStates();

    loadingState?.classList.remove(
        "hidden"
    );


    // ==========================================
    // START LIONEX GENERATION ANIMATION
    // ==========================================

    if (
        window.LionexGeneration &&
        typeof window.LionexGeneration.startImage === "function"
    ) {

        try {

            window.LionexGeneration.startImage(
                ".output-panel"
            );

        }
        catch (error) {

            console.error(
                "Unable to start generation animation:",
                error
            );

        }

    }

}

function stopGenerationAnimation() {

    if (!window.LionexGeneration) {
        return;
    }


    try {

        if (
            typeof window.LionexGeneration.stop ===
            "function"
        ) {

            window.LionexGeneration.stop();

        }

    }
    catch (error) {

        console.error(
            "Unable to stop generation animation:",
            error
        );

    }

}


function showResult() {

    stopGenerationAnimation();

    hideAllStates();

    resultState?.classList.remove(
        "hidden"
    );

}


function showError(message) {

    stopGenerationAnimation();

    hideAllStates();

    if (errorMessage) {

        errorMessage.textContent =
            message ||
            "Image generation failed.";

    }

    errorState?.classList.remove(
        "hidden"
    );

}


    /* =====================================================
       PROGRESS
    ====================================================== */

    function setProgress(
        percent,
        title = null,
        message = null
    ) {

        const safePercent =
            Math.max(
                0,
                Math.min(
                    100,
                    Number(percent) || 0
                )
            );


        if (progressFill) {

            progressFill.style.width =
                `${safePercent}%`;

        }


        if (progressValue) {

            progressValue.textContent =
                `${Math.round(safePercent)}%`;

        }


        if (
            title &&
            loadingTitle
        ) {

            loadingTitle.textContent =
                title;

        }


        if (
            message &&
            loadingMessage
        ) {

            loadingMessage.textContent =
                message;

        }

    }


    /* =====================================================
       VALIDATION
    ====================================================== */

    function validateGeneration() {

        const prompt =
            promptInput?.value.trim() ||
            "";

        if (!prompt) {

            return {

                valid: false,

                message:
                    "Describe the image you want to create."

            };

        }


        if (prompt.length < 3) {

            return {

                valid: false,

                message:
                    "Your prompt is too short."

            };

        }


        return {

            valid: true

        };

    }


    /* =====================================================
       BUILD PAYLOAD
    ====================================================== */

function buildPayload() {

    const prompt =
        promptInput?.value.trim() || "";

    const model =
        modelSelect?.value || "auto";

    const aspectRatio =
        aspectRatioSelect?.value || "1:1";

    const resolution =
        qualitySelect?.value || "1K";

    const style =
        styleSelect?.value || "auto";

    const negativePromptValue =
        negativePrompt?.value.trim() || "";

    const seed =
        seedInput?.value
            ? Number(seedInput.value)
            : null;


    return {

        type: "image",

        prompt: prompt,

        model: model,

        resolution: resolution,

        aspect_ratio: aspectRatio,

        style: style,

        negative_prompt:
            negativePromptValue,

        seed: seed

    };

}


    /* =====================================================
       GENERATION API

       Browser talks ONLY to Lionex Flask.
       Provider/API keys stay server-side.
    ====================================================== */

    async function createGeneration() {

        if (state.isGenerating) {
            return;
        }


        const validation =
            validateGeneration();


        if (!validation.valid) {

            showError(
                validation.message
            );

            return;

        }


        state.isGenerating =
            true;


        if (generateButton) {

            generateButton.disabled =
                true;

        }


        showLoading();


        setProgress(

            5,

            "Starting generation",

            "Preparing your image..."

        );


        try {

            const response =
                await fetch(
                    "/studio/api/generate",
                    {

                        method:
                            "POST",

                        headers: {

                            "Content-Type":
                                "application/json"

                        },

                        body:
                            JSON.stringify(
                                buildPayload()
                            )

                    }
                );


            const data =
                await response.json();


            if (!response.ok) {

                throw new Error(

                    data.message ||

                    data.error ||

                    "Unable to start image generation."

                );

            }


            const jobId =
                data.job_id ||
                data.job?.id ||
                data.id;


            if (!jobId) {

                /*
                 * Some backends may return
                 * the completed image immediately.
                 */

                const directUrl =

                    data.image_url ||

                    data.output_url ||

                    data.url;


                if (directUrl) {

                    displayGeneratedImage(

                        directUrl,

                        data.output_id ||
                        null,

                        data.quality ||
                        "1K"

                    );

                    return;

                }


                throw new Error(
                    "Generation started but no job ID was returned."
                );

            }


            state.currentJobId =
                jobId;


            setProgress(

                15,

                "Creating your image",

                "Your generation is now processing..."

            );


            await pollGeneration(
                jobId
            );

        }

        catch (error) {

            console.error(
                "Image generation error:",
                error
            );


            state.isGenerating =
                false;


            if (generateButton) {

                generateButton.disabled =
                    false;

            }


            showError(
                error.message
            );

        }

    }


    /* =====================================================
       JOB POLLING
    ====================================================== */

    async function pollGeneration(jobId) {

        const maxAttempts =
            180;

        let attempts =
            0;


        while (
            attempts <
            maxAttempts
        ) {

            attempts++;


            await wait(
                2000
            );


            const response =
                await fetch(

                    `/studio/api/jobs/${encodeURIComponent(jobId)}`,

                    {

                        method:
                            "GET",

                        headers: {

                            "Accept":
                                "application/json"

                        }

                    }

                );


            const data =
                await response.json();


            if (!response.ok) {

                throw new Error(

                    data.message ||

                    data.error ||

                    "Unable to check generation status."

                );

            }


            const status =
                String(

                    data.status ||
                    data.job?.status ||
                    ""

                ).toLowerCase();


            const progress =
                Number(

                    data.progress ||

                    data.job?.progress ||

                    Math.min(
                        90,
                        15 + attempts * 2
                    )

                );


            if (
                status === "queued" ||
                status === "pending"
            ) {

                setProgress(

                    Math.min(
                        progress,
                        30
                    ),

                    "Waiting in queue",

                    "Your generation will begin shortly..."

                );

                continue;

            }


            if (
                status === "processing" ||
                status === "running" ||
                status === "generating"
            ) {

                setProgress(

                    Math.min(
                        progress,
                        92
                    ),

                    "Creating your image",

                    "Rendering details, lighting and composition..."

                );

                continue;

            }


            if (
                status === "completed" ||
                status === "complete" ||
                status === "succeeded" ||
                status === "success"
            ) {

const imageUrl =

    data.image_url ||

    data.output_url ||

    data.output?.file_url ||

    data.output?.url ||

    data.job?.output?.file_url ||

    data.job?.output?.url ||

    data.result?.file_url ||

    data.result?.url ||

    data.url;


                if (!imageUrl) {

                    throw new Error(
                        "Generation completed but no image was returned."
                    );

                }


                displayGeneratedImage(

                    imageUrl,

                    data.output_id ||

                    data.output?.id ||

                    null,

                    data.quality ||
                    "1K"

                );


                return;

            }


            if (
                status === "failed" ||
                status === "error" ||
                status === "cancelled"
            ) {

                throw new Error(

                    data.message ||

                    data.error ||

                    "Image generation failed."

                );

            }

        }


        throw new Error(
            "Generation timed out. Please try again."
        );

    }


    /* =====================================================
       DISPLAY RESULT
    ====================================================== */

    function displayGeneratedImage(
        imageUrl,
        outputId = null,
        quality = "1K"
    ) {

        state.isGenerating =
            false;

        state.currentImageUrl =
            imageUrl;

        state.currentOutputId =
            outputId;

        state.currentQuality =
            quality;


        if (generatedImage) {

            generatedImage.src =
                imageUrl;

            generatedImage.alt =
                promptInput?.value.trim() ||
                "Generated image";

        }


        setProgress(
            100
        );


        showResult();


        if (generateButton) {

            generateButton.disabled =
                false;

        }

    }


    /* =====================================================
       REGENERATE
    ====================================================== */

    if (regenerateButton) {

        regenerateButton.addEventListener(
            "click",
            createGeneration
        );

    }


    /* =====================================================
       GENERATE
    ====================================================== */

    if (generateButton) {

        generateButton.addEventListener(
            "click",
            createGeneration
        );

    }


    /* =====================================================
       RETRY
    ====================================================== */

    if (retryButton) {

        retryButton.addEventListener(
            "click",
            () => {

                showEmpty();

                promptInput?.focus();

            }
        );

    }


    /* =====================================================
       ENHANCE TO 2K

       Endpoint will be implemented server-side.
    ====================================================== */

    if (enhance2KButton) {

        enhance2KButton.addEventListener(
            "click",
            async () => {

                if (
                    !state.currentImageUrl
                ) {

                    showError(
                        "Generate an image before enhancing it."
                    );

                    return;

                }


                enhance2KButton.disabled =
                    true;


                showLoading();


                setProgress(

                    10,

                    "Enhancing to 2K",

                    "Improving resolution and preserving detail..."

                );


                try {

                    const response =
                        await fetch(
                            "/studio/api/enhance",
                            {

                                method:
                                    "POST",

                                headers: {

                                    "Content-Type":
                                        "application/json"

                                },

                                body:
                                    JSON.stringify({

                                        output_id:
                                            state.currentOutputId,

                                        image_url:
                                            state.currentImageUrl,

                                        target:
                                            "2K"

                                    })

                            }
                        );


                    const data =
                        await response.json();


                    if (!response.ok) {

                        throw new Error(

                            data.message ||

                            data.error ||

                            "2K enhancement failed."

                        );

                    }


                    const enhancedUrl =

                        data.image_url ||

                        data.output_url ||

                        data.url;


                    if (!enhancedUrl) {

                        throw new Error(
                            "Enhancement completed but no image was returned."
                        );

                    }


                    displayGeneratedImage(

                        enhancedUrl,

                        data.output_id ||
                        state.currentOutputId,

                        "2K"

                    );

                }

                catch (error) {

                    console.error(
                        "Enhancement error:",
                        error
                    );


                    showError(
                        error.message
                    );

                }

                finally {

                    enhance2KButton.disabled =
                        false;

                }

            }
        );

    }


    /* =====================================================
       DOWNLOAD

       Prefer backend download endpoint so remote provider
       URLs don't create browser/CORS download problems.
    ====================================================== */

    if (downloadButton) {

        downloadButton.addEventListener(
            "click",
            () => {

                if (
                    !state.currentImageUrl
                ) {

                    showError(
                        "No image is available to download."
                    );

                    return;

                }


                if (state.currentOutputId) {

                    window.location.href =

                        `/studio/api/outputs/${encodeURIComponent(
                            state.currentOutputId
                        )}/download`;

                    return;

                }


                const anchor =
                    document.createElement(
                        "a"
                    );


                anchor.href =
                    state.currentImageUrl;

                anchor.download =
                    `mystudio-${Date.now()}.png`;

                anchor.rel =
                    "noopener";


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

    if (favoriteButton) {

        favoriteButton.addEventListener(
            "click",
            async () => {

                if (
                    !state.currentOutputId
                ) {

                    return;

                }


                try {

                    const response =
                        await fetch(
                            "/studio/api/favorites",
                            {

                                method:
                                    "POST",

                                headers: {

                                    "Content-Type":
                                        "application/json"

                                },

                                body:
                                    JSON.stringify({

                                        output_id:
                                            state.currentOutputId

                                    })

                            }
                        );


                    if (!response.ok) {

                        throw new Error(
                            "Unable to update favorite."
                        );

                    }


                    state.favorited =
                        !state.favorited;


                    favoriteButton
                        .classList
                        .toggle(
                            "active",
                            state.favorited
                        );


                    const icon =
                        favoriteButton.querySelector(
                            "i"
                        );


                    if (icon) {

                        icon.classList.toggle(
                            "fa-solid",
                            state.favorited
                        );

                        icon.classList.toggle(
                            "fa-regular",
                            !state.favorited
                        );

                    }

                }

                catch (error) {

                    console.error(
                        error
                    );

                }

            }
        );

    }


    /* =====================================================
       ANIMATE IMAGE → VIDEO

       Pass generated image into Video Studio.
       Later we can persist selection server-side instead.
    ====================================================== */

    if (animateButton) {

        animateButton.addEventListener(
            "click",
            () => {

                if (
                    !state.currentImageUrl
                ) {

                    showError(
                        "Generate an image before animating it."
                    );

                    return;

                }


                sessionStorage.setItem(

                    "mystudioAnimateImage",

                    state.currentImageUrl

                );


                window.location.href =
                    "/studio/videos?mode=image";

            }
        );

    }


    /* =====================================================
       UTILITY
    ====================================================== */

    function wait(ms) {

        return new Promise(
            resolve =>
                setTimeout(
                    resolve,
                    ms
                )
        );

    }


    /* =====================================================
       PUBLIC API
    ====================================================== */

    window.MyStudioImage = {

        generate:
            createGeneration,


        getState() {

            return {

                ...state,

                payload:
                    buildPayload()

            };

        },


        showProgress:
            setProgress,


        showResult(
            url,
            outputId = null,
            quality = "1K"
        ) {

            displayGeneratedImage(

                url,

                outputId,

                quality

            );

        },


        showError,


        reset:
            showEmpty

    };


    /* =====================================================
       INITIALIZE
    ====================================================== */

    showEmpty();

});
