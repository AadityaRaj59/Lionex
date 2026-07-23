# =========================================================
# LIONEX MYSTUDIO — IMAGE GENERATION SERVICE
# =========================================================

import os
import uuid
import mimetypes

from pathlib import Path
from urllib.parse import quote

import requests

from dotenv import load_dotenv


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
# UPLOAD ROOT
# =========================================================

UPLOAD_ROOT = (
    BASE_DIR
    / "static"
    / "uploads"
)


# =========================================================
# POLLINATIONS CONFIG
# =========================================================

POLLINATIONS_BASE_URL = (
    "https://gen.pollinations.ai"
)

REQUEST_TIMEOUT = 180


# =========================================================
# IMAGE MODELS
# =========================================================
#
# These aliases are intentionally centralized.
#
# IMPORTANT:
# Pollinations can change model availability or access.
# If a model is unavailable for your account, change only
# this mapping instead of rewriting the generation logic.
#
# Models seen in your Pollinations model selector:
#
# flux
# kontext
# klein
# gptimage
# gptimage-large
# gpt-image-2
# grok-imagine
# grok-imagine-pro
# ideogram-v4-balanced
# ideogram-v4-quality
# ideogram-v4-turbo
# nanobanana
# nanobanana-2
# nanobanana-2-lite
# nanobanana-pro
# nova-canvas
# p-image
# p-image-edit
#
# =========================================================

MODEL_ALIASES = {

    # -----------------------------------------------------
    # Lionex smart aliases
    # -----------------------------------------------------

    "auto":
        "flux",

    "fast":
        "flux",

    "economy":
        "flux",

    "standard":
        "flux",

    "quality":
        "nanobanana-2",

    "pro":
        "nanobanana-pro",

    "ultra":
        "gpt-image-2",

    # -----------------------------------------------------
    # Direct Pollinations models
    # -----------------------------------------------------

    "flux":
        "flux",

    "kontext":
        "kontext",

    "klein":
        "klein",

    "gptimage":
        "gptimage",

    "gptimage-large":
        "gptimage-large",

    "gpt-image-2":
        "gpt-image-2",

    "grok-imagine":
        "grok-imagine",

    "grok-imagine-pro":
        "grok-imagine-pro",

    "ideogram-v4-balanced":
        "ideogram-v4-balanced",

    "ideogram-v4-quality":
        "ideogram-v4-quality",

    "ideogram-v4-turbo":
        "ideogram-v4-turbo",

    "nanobanana":
        "nanobanana",

    "nanobanana-2":
        "nanobanana-2",

    "nanobanana-2-lite":
        "nanobanana-2-lite",

    "nanobanana-pro":
        "nanobanana-pro",

    "nova-canvas":
        "nova-canvas",

    "p-image":
        "p-image",

    "p-image-edit":
        "p-image-edit"
}


# =========================================================
# QUALITY ESCALATION
# =========================================================
#
# Used when the frontend later sends:
#
# quality_level = 0
# quality_level = 1
# quality_level = 2
# quality_level = 3
#
# Example:
#
# First generation:
#     Flux
#
# Regenerate better:
#     Nano Banana 2
#
# Higher quality:
#     Nano Banana Pro
#
# Maximum:
#     GPT Image 2
#
# =========================================================

QUALITY_MODEL_CHAIN = [

    "flux",

    "nanobanana-2",

    "nanobanana-pro",

    "gpt-image-2"

]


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

def get_pollinations_api_key():

    api_key = os.getenv(
        "POLLINATIONS_API_KEY"
    )

    if not api_key:

        raise RuntimeError(
            "POLLINATIONS_API_KEY is not configured."
        )

    return api_key


# =========================================================
# SAFE USER FOLDER
# =========================================================

def safe_user_folder(
    user
):

    if not user:

        raise ValueError(
            "User is required for generation storage."
        )

    safe_name = "".join(

        character

        if (
            character.isalnum()
            or character in {
                "_",
                "-"
            }
        )

        else "_"

        for character in str(user)

    )

    safe_name = (
        safe_name
        .strip("._")
    )

    if not safe_name:

        raise ValueError(
            "Invalid user folder."
        )

    return safe_name


# =========================================================
# USER GENERATION DIRECTORY
# =========================================================

def get_generation_directory(
    user,
    generation_type="image"
):

    user_folder = safe_user_folder(
        user
    )

    if generation_type == "image":

        media_folder = (
            "gen_photo"
        )

    elif generation_type == "video":

        media_folder = (
            "gen_video"
        )

    else:

        raise ValueError(
            "Unsupported generation storage type."
        )

    directory = (

        UPLOAD_ROOT

        / user_folder

        / media_folder

    )

    directory.mkdir(
        parents=True,
        exist_ok=True
    )

    return directory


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

        "512":
            "512",

        "512PX":
            "512",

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
            "4K"

    }

    value = aliases.get(
        value,
        value
    )

    if value not in VALID_RESOLUTIONS:

        raise ValueError(
            f"Unsupported image resolution: "
            f"{resolution}"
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
            f"Unsupported aspect ratio: "
            f"{aspect_ratio}"
        )

    return value


# =========================================================
# DIMENSIONS
# =========================================================

def get_dimensions(
    resolution,
    aspect_ratio
):

    base_sizes = {

        "512":
            512,

        "1K":
            1024,

        "2K":
            2048,

        "4K":
            4096

    }

    base = base_sizes.get(
        resolution,
        1024
    )

    try:

        ratio_width, ratio_height = (
            aspect_ratio.split(":")
        )

        ratio_width = float(
            ratio_width
        )

        ratio_height = float(
            ratio_height
        )

    except Exception:

        ratio_width = 1

        ratio_height = 1


    if ratio_width >= ratio_height:

        width = base

        height = int(
            base
            * ratio_height
            / ratio_width
        )

    else:

        height = base

        width = int(
            base
            * ratio_width
            / ratio_height
        )


    # Keep dimensions sensible for image APIs.

    width = max(
        256,
        width
    )

    height = max(
        256,
        height
    )


    # Round dimensions to multiples of 8.

    width = (
        width
        // 8
        * 8
    )

    height = (
        height
        // 8
        * 8
    )

    return (
        width,
        height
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
            "unless essential to the request: "

            + str(
                negative_prompt
            ).strip()

        )

    return final_prompt


# =========================================================
# RESOLVE MODEL
# =========================================================

def resolve_model(
    model="auto",
    quality_level=0
):

    requested = (

        str(
            model
            or "auto"
        )
        .strip()
        .lower()

    )


    # -----------------------------------------------------
    # Explicit model
    # -----------------------------------------------------

    if requested != "auto":

        selected = MODEL_ALIASES.get(
            requested
        )

        if not selected:

            raise ValueError(
                f"Unsupported image model: "
                f"{model}"
            )

        return selected


    # -----------------------------------------------------
    # Automatic quality routing
    # -----------------------------------------------------

    try:

        quality_level = int(
            quality_level
        )

    except Exception:

        quality_level = 0


    quality_level = max(
        0,
        min(
            quality_level,
            len(
                QUALITY_MODEL_CHAIN
            ) - 1
        )
    )

    return QUALITY_MODEL_CHAIN[
        quality_level
    ]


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
            ".webp",

        "image/avif":
            ".avif"

    }

    extension = extension_map.get(
        mime_type
    )

    if extension:

        return extension


    guessed = mimetypes.guess_extension(
        mime_type
        or ""
    )

    if guessed:

        return guessed

    return ".jpg"


# =========================================================
# SAVE GENERATED IMAGE
# =========================================================

def save_generated_image(
    user,
    image_bytes,
    mime_type
):

    output_directory = (
        get_generation_directory(

            user=user,

            generation_type="image"

        )
    )

    extension = get_extension(
        mime_type
    )

    filename = (

        f"{uuid.uuid4().hex}"

        f"{extension}"

    )

    output_path = (

        output_directory

        / filename

    )

    with open(
        output_path,
        "wb"
    ) as file:

        file.write(
            image_bytes
        )

    user_folder = safe_user_folder(
        user
    )

    output_url = (

        f"/static/uploads/"

        f"{user_folder}/"

        f"gen_photo/"

        f"{filename}"

    )

    return (
        output_path,
        output_url
    )


# =========================================================
# POLLINATIONS REQUEST
# =========================================================

def request_pollinations_image(
    prompt,
    model,
    width,
    height
):

    api_key = (
        get_pollinations_api_key()
    )


    # Prompt is URL encoded because Pollinations image
    # generation supports prompt-based generation paths.

    encoded_prompt = quote(
        prompt,
        safe=""
    )

    url = (

        f"{POLLINATIONS_BASE_URL}"

        f"/image/"

        f"{encoded_prompt}"

    )


    params = {

        "model":
            model,

        "width":
            width,

        "height":
            height,

        "nologo":
            "true"

    }


    headers = {

        "Authorization":
            f"Bearer {api_key}",

        "Accept":
            "image/*"

    }


    response = requests.get(

        url,

        params=params,

        headers=headers,

        timeout=REQUEST_TIMEOUT

    )


    if not response.ok:

        error_text = (
            response.text[:1000]
            if response.text
            else "No response body."
        )

        raise RuntimeError(

            f"Pollinations image generation failed "

            f"with HTTP {response.status_code}: "

            f"{error_text}"

        )


    content_type = (

        response.headers.get(
            "Content-Type",
            ""
        )

        .split(";")[0]

        .strip()

        .lower()

    )


    if not content_type.startswith(
        "image/"
    ):

        raise RuntimeError(

            "Pollinations returned a non-image response: "

            + (
                response.text[:500]
                if response.text
                else content_type
            )

        )


    image_bytes = (
        response.content
    )


    if not image_bytes:

        raise RuntimeError(
            "Pollinations returned an empty image."
        )


    return (
        image_bytes,
        content_type
    )


# =========================================================
# GENERATE IMAGE
# =========================================================

def generate_image(
    user,
    prompt,
    negative_prompt=None,
    model="auto",
    resolution="1K",
    aspect_ratio="1:1",
    quality_level=0
):

    """
    Generate one image through Pollinations.

    Storage:

        static/uploads/<user>/gen_photo/

    Automatic model escalation:

        quality_level 0
            Flux

        quality_level 1
            Nano Banana 2

        quality_level 2
            Nano Banana Pro

        quality_level 3
            GPT Image 2

    Explicit model selection overrides quality_level.
    """


    # -----------------------------------------------------
    # USER
    # -----------------------------------------------------

    if not user:

        raise ValueError(
            "User is required for image generation."
        )


    # -----------------------------------------------------
    # NORMALIZE
    # -----------------------------------------------------

    resolution = normalize_resolution(
        resolution
    )

    aspect_ratio = normalize_aspect_ratio(
        aspect_ratio
    )


    # -----------------------------------------------------
    # MODEL
    # -----------------------------------------------------

    selected_model = resolve_model(

        model=model,

        quality_level=quality_level

    )


    # -----------------------------------------------------
    # PROMPT
    # -----------------------------------------------------

    final_prompt = build_prompt(

        prompt=prompt,

        negative_prompt=
            negative_prompt

    )


    # -----------------------------------------------------
    # DIMENSIONS
    # -----------------------------------------------------

    (
        width,
        height

    ) = get_dimensions(

        resolution=
            resolution,

        aspect_ratio=
            aspect_ratio

    )


    # -----------------------------------------------------
    # GENERATE
    # -----------------------------------------------------

    (
        generated_bytes,
        mime_type

    ) = request_pollinations_image(

        prompt=
            final_prompt,

        model=
            selected_model,

        width=
            width,

        height=
            height

    )


    # -----------------------------------------------------
    # SAVE
    # -----------------------------------------------------

    (
        output_path,
        output_url

    ) = save_generated_image(

        user=
            user,

        image_bytes=
            generated_bytes,

        mime_type=
            mime_type

    )


    # -----------------------------------------------------
    # RESULT
    # -----------------------------------------------------

    return {

        "provider":
            "pollinations",

        "model":
            selected_model,

        "requested_model":
            model,

        "quality_level":
            quality_level,

        "resolution":
            resolution,

        "aspect_ratio":
            aspect_ratio,

        "width":
            width,

        "height":
            height,

        "output_path":
            str(
                output_path
            ),

        "output_url":
            output_url,

        "mime_type":
            mime_type

    }
