# =========================================================
# LIONEX MYSTUDIO — GOOGLE IMAGE GENERATION SERVICE
# =========================================================

import os
import uuid

from pathlib import Path
from dotenv import load_dotenv

from google import genai
from google.genai import types


# =========================================================
# PATHS / ENVIRONMENT
# =========================================================

BASE_DIR = (
    Path(__file__)
    .resolve()
    .parent
    .parent
)

ENV_FILE = (
    BASE_DIR
    / ".env"
)

load_dotenv(
    dotenv_path=ENV_FILE
)


# =========================================================
# OUTPUT DIRECTORY
# =========================================================

OUTPUT_DIRECTORY = (
    BASE_DIR
    / "static"
    / "uploads"
    / "studio"
    / "images"
)


# =========================================================
# GOOGLE IMAGE MODELS
# =========================================================

MODEL_NANO_BANANA_2_LITE = (
    "gemini-3.1-flash-lite-image"
)

MODEL_NANO_BANANA_2 = (
    "gemini-3.1-flash-image"
)

MODEL_NANO_BANANA_PRO = (
    "gemini-3-pro-image"
)

MODEL_NANO_BANANA_LEGACY = (
    "gemini-2.5-flash-image"
)


# =========================================================
# PUBLIC MODEL ALIASES
#
# These are the names Lionex frontend/backend can use
# without exposing Google's internal naming everywhere.
# =========================================================

MODEL_ALIASES = {

    # Automatic routing
    "auto":
        "auto",

    # Lionex-friendly modes
    "fast":
        MODEL_NANO_BANANA_2_LITE,

    "economy":
        MODEL_NANO_BANANA_2_LITE,

    "standard":
        MODEL_NANO_BANANA_2,

    "quality":
        MODEL_NANO_BANANA_2,

    "pro":
        MODEL_NANO_BANANA_PRO,

    "ultra":
        MODEL_NANO_BANANA_PRO,

    "legacy":
        MODEL_NANO_BANANA_LEGACY,

    # Nano Banana names
    "nano-banana-2-lite":
        MODEL_NANO_BANANA_2_LITE,

    "nano-banana-2":
        MODEL_NANO_BANANA_2,

    "nano-banana-pro":
        MODEL_NANO_BANANA_PRO,

    "nano-banana":
        MODEL_NANO_BANANA_LEGACY,

    # Exact Google model IDs
    MODEL_NANO_BANANA_2_LITE:
        MODEL_NANO_BANANA_2_LITE,

    MODEL_NANO_BANANA_2:
        MODEL_NANO_BANANA_2,

    MODEL_NANO_BANANA_PRO:
        MODEL_NANO_BANANA_PRO,

    MODEL_NANO_BANANA_LEGACY:
        MODEL_NANO_BANANA_LEGACY
}


# =========================================================
# SUPPORTED RESOLUTIONS
# =========================================================

VALID_RESOLUTIONS = {
    "512",
    "1K",
    "2K",
    "4K"
}


# =========================================================
# SUPPORTED ASPECT RATIOS
# =========================================================

VALID_ASPECT_RATIOS = {

    "1:1",

    "1:4",
    "1:8",

    "2:3",
    "3:2",

    "3:4",
    "4:3",

    "4:5",
    "5:4",

    "4:1",
    "8:1",

    "9:16",
    "16:9",

    "21:9"

}


# =========================================================
# API KEY
# =========================================================

def get_api_key():


    api_key = os.getenv(
        "GEMINI_IMAGE"
    )

    if not api_key:

        raise RuntimeError(
            "GEMINI_IMAGE is not configured."
        )

    return api_key


# =========================================================
# CLIENT
# =========================================================

def get_gemini_client():

    return genai.Client(
        api_key=get_api_key()
    )


# =========================================================
# NORMALIZE RESOLUTION
# =========================================================

def normalize_resolution(
    resolution
):

    if not resolution:

        return "1K"

    value = (
        str(resolution)
        .strip()
        .upper()
    )

    aliases = {

        "1024":
            "1K",

        "1024PX":
            "1K",

        "1K":
            "1K",

        "2048":
            "2K",

        "2048PX":
            "2K",

        "2K":
            "2K",

        "4096":
            "4K",

        "4096PX":
            "4K",

        "4K":
            "4K",

        "512":
            "512",

        "512PX":
            "512"

    }

    value = aliases.get(
        value,
        value
    )

    if value not in VALID_RESOLUTIONS:

        raise ValueError(
            f"Unsupported image resolution: {resolution}"
        )

    return value


# =========================================================
# NORMALIZE ASPECT RATIO
# =========================================================

def normalize_aspect_ratio(
    aspect_ratio
):

    if not aspect_ratio:

        return "1:1"

    value = (
        str(aspect_ratio)
        .strip()
    )

    if value not in VALID_ASPECT_RATIOS:

        raise ValueError(
            f"Unsupported aspect ratio: {aspect_ratio}"
        )

    return value


# =========================================================
# AUTO MODEL ROUTER
# =========================================================

def choose_auto_model(
    resolution
):

    """
    Lionex automatic routing.

    1K / 2K:
        Nano Banana 2 provides the best general balance.

    4K:
        Nano Banana Pro is used for premium final output.

    512:
        Nano Banana 2 supports 0.5K output.
    """

    if resolution == "4K":

        return MODEL_NANO_BANANA_PRO

    return MODEL_NANO_BANANA_2


# =========================================================
# RESOLVE MODEL
# =========================================================

def resolve_model(
    model=None,
    resolution="1K"
):

    requested = (
        str(model).strip()
        if model
        else "auto"
    )

    requested_lower = (
        requested.lower()
    )

    selected = MODEL_ALIASES.get(
        requested_lower
    )

    if not selected:

        # Allow exact model IDs if already valid.
        selected = MODEL_ALIASES.get(
            requested
        )

    if not selected:

        raise ValueError(
            f"Unsupported image model: {requested}"
        )

    if selected == "auto":

        selected = choose_auto_model(
            resolution
        )

    return selected


# =========================================================
# VALIDATE MODEL + RESOLUTION
# =========================================================

def validate_model_resolution(
    model,
    resolution
):

    
 #   Nano Banana 2 Lite:
  #      1K only.

   # Legacy Nano Banana:
    #    1024 / 1K generation.

   # Nano Banana 2:
    #    512, 1K, 2K, 4K.

   # Nano Banana Pro:
    #    1K, 2K, 4K.
   # */

    if (
        model
        == MODEL_NANO_BANANA_2_LITE
        and resolution != "1K"
    ):

        raise ValueError(
            "Nano Banana 2 Lite supports 1K output only."
        )

    if (
        model
        == MODEL_NANO_BANANA_LEGACY
        and resolution != "1K"
    ):

        raise ValueError(
            "Legacy Nano Banana supports 1K output only."
        )

    if (
        model
        == MODEL_NANO_BANANA_PRO
        and resolution == "512"
    ):

        raise ValueError(
            "Nano Banana Pro does not support 512 output."
        )


# =========================================================
# BUILD PROMPT
# =========================================================

def build_prompt(
    prompt,
    negative_prompt=None
):

    if not prompt:

        raise ValueError(
            "Image prompt is required."
        )

    final_prompt = (
        str(prompt)
        .strip()
    )

    if not final_prompt:

        raise ValueError(
            "Image prompt is required."
        )

    if (
        negative_prompt
        and str(
            negative_prompt
        ).strip()
    ):

        final_prompt += (

            "\n\nAvoid these unwanted elements "
            "unless they are essential to the request: "

            + str(
                negative_prompt
            ).strip()

        )

    return final_prompt


# =========================================================
# CREATE GENERATION CONFIG
# =========================================================

def create_generation_config(
    model,
    resolution,
    aspect_ratio
):

  

    image_config = {

        "aspect_ratio":
            aspect_ratio

    }

    if model in {

        MODEL_NANO_BANANA_2,
        MODEL_NANO_BANANA_PRO

    }:

        image_config[
            "image_size"
        ] = resolution

    elif (
        model
        == MODEL_NANO_BANANA_2_LITE
    ):

        # Lite currently uses 1K only.
        # No higher-resolution request is sent.
        pass

    elif (
        model
        == MODEL_NANO_BANANA_LEGACY
    ):

        # Gemini 2.5 Flash Image:
        # native 1K output.
        pass

    return types.GenerateContentConfig(

        response_modalities=[
            "IMAGE"
        ],

        image_config=
            types.ImageConfig(
                **image_config
            )

    )


# =========================================================
# EXTRACT IMAGE
# =========================================================

def extract_generated_image(
    response
):

    if not response:

        raise RuntimeError(
            "Google returned an empty response."
        )

    candidates = getattr(
        response,
        "candidates",
        None
    )

    if not candidates:

        raise RuntimeError(
            "Google returned no generation candidates."
        )

    for candidate in candidates:

        content = getattr(
            candidate,
            "content",
            None
        )

        if not content:

            continue

        parts = getattr(
            content,
            "parts",
            []
        )

        for part in parts:

            inline_data = getattr(
                part,
                "inline_data",
                None
            )

            if not inline_data:

                continue

            data = getattr(
                inline_data,
                "data",
                None
            )

            if not data:

                continue

            mime_type = (

                getattr(
                    inline_data,
                    "mime_type",
                    None
                )

                or "image/png"

            )

            return (
                data,
                mime_type
            )

    raise RuntimeError(
        "Google completed the request but did not return an image."
    )


# =========================================================
# FILE EXTENSION
# =========================================================

def get_extension(
    mime_type
):

    extension_map = {

        "image/png":
            ".png",

        "image/jpeg":
            ".jpg",

        "image/jpg":
            ".jpg",

        "image/webp":
            ".webp"

    }

    return extension_map.get(
        mime_type,
        ".png"
    )


# =========================================================
# SAVE GENERATED IMAGE
# =========================================================

def save_generated_image(
    image_bytes,
    mime_type
):

    OUTPUT_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True
    )

    extension = get_extension(
        mime_type
    )

    filename = (
        f"{uuid.uuid4().hex}"
        f"{extension}"
    )

    output_path = (
        OUTPUT_DIRECTORY
        / filename
    )

    with open(
        output_path,
        "wb"
    ) as file:

        file.write(
            image_bytes
        )

    output_url = (

        "/static/uploads/"
        "studio/images/"
        + filename

    )

    return (
        output_path,
        output_url
    )


# =========================================================
# GENERATE IMAGE
# =========================================================

def generate_image(
    prompt,
    negative_prompt=None,
    model="auto",
    resolution="1K",
    aspect_ratio="1:1"
):

    """
    Generate one image through Google's Gemini /
    Nano Banana image family.

    Supported Lionex modes:

        auto
        fast
        economy
        standard
        quality
        pro
        ultra

    Direct model aliases are also supported:

        nano-banana-2-lite
        nano-banana-2
        nano-banana-pro
        nano-banana

    Resolution:

        512
        1K
        2K
        4K

    Returns metadata ready to store in studio_jobs.
    """

    # -----------------------------------------------------
    # Normalize request
    # -----------------------------------------------------

    resolution = normalize_resolution(
        resolution
    )

    aspect_ratio = normalize_aspect_ratio(
        aspect_ratio
    )

    selected_model = resolve_model(
        model=model,
        resolution=resolution
    )

    validate_model_resolution(
        model=selected_model,
        resolution=resolution
    )

    final_prompt = build_prompt(
        prompt=prompt,
        negative_prompt=negative_prompt
    )


    # -----------------------------------------------------
    # Client
    # -----------------------------------------------------

    client = get_gemini_client()


    # -----------------------------------------------------
    # Generation configuration
    # -----------------------------------------------------

    config = create_generation_config(

        model=selected_model,

        resolution=resolution,

        aspect_ratio=aspect_ratio

    )


    # -----------------------------------------------------
    # Google generation request
    # -----------------------------------------------------

    response = client.models.generate_content(

        model=selected_model,

        contents=[
            final_prompt
        ],

        config=config

    )


    # -----------------------------------------------------
    # Extract image
    # -----------------------------------------------------

    (
        generated_bytes,
        mime_type
    ) = extract_generated_image(
        response
    )


    # -----------------------------------------------------
    # Save image
    # -----------------------------------------------------

    (
        output_path,
        output_url
    ) = save_generated_image(

        image_bytes=
            generated_bytes,

        mime_type=
            mime_type

    )


    # -----------------------------------------------------
    # Result
    # -----------------------------------------------------

    return {

        "provider":
            "google_gemini",

        "model":
            selected_model,

        "requested_model":
            model,

        "resolution":
            resolution,

        "aspect_ratio":
            aspect_ratio,

        "output_path":
            str(output_path),

        "output_url":
            output_url,

        "mime_type":
            mime_type

    }
