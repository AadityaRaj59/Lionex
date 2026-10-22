import os
import uuid
import json
import subprocess
from pathlib import Path

from flask import current_app


# CONFIG

ALLOWED_VIDEO_EXTENSIONS = {
    "mp4",
    "mov",
    "mkv",
    "webm"
}


# DIRECTORY MANAGEMENT

def ensure_video_dirs(username):
    """
    Create all required video directories for a user.
    """

    base = Path(current_app.config["UPLOAD_FOLDER"]) / username

    originals = base / "videos" / "originals"
    compressed = base / "videos" / "compressed"
    thumbnails = base / "videos" / "thumbnails"

    originals.mkdir(parents=True, exist_ok=True)
    compressed.mkdir(parents=True, exist_ok=True)
    thumbnails.mkdir(parents=True, exist_ok=True)

    return {
        "base": base,
        "originals": originals,
        "compressed": compressed,
        "thumbnails": thumbnails,
    }


# FILE HELPERS

def allowed_video(filename):
    """
    Check whether uploaded extension is allowed.
    """

    if "." not in filename:
        return False

    extension = filename.rsplit(".", 1)[1].lower()

    return extension in ALLOWED_VIDEO_EXTENSIONS


def generate_filename(filename):
    """
    Generate a secure unique filename.
    """

    extension = filename.rsplit(".", 1)[1].lower()

    return f"{uuid.uuid4().hex}.{extension}"


def save_original_video(file, username):
    """
    Save uploaded video.
    """

    folders = ensure_video_dirs(username)

    filename = generate_filename(file.filename)

    destination = folders["originals"] / filename

    file.save(destination)

    return {
        "filename": filename,
        "path": str(destination),
        "folders": folders
    }


# VIDEO COMPRESSION

def compress_video(input_path, output_path):
    """Transcode to H.264/AAC, capped at 720p dimensions."""
    scale_filter = (
        "scale="
        "w='if(gte(iw,ih),min(iw,1280),min(iw,720))':"
        "h='if(gte(iw,ih),min(ih,720),min(ih,1280))':"
        "force_original_aspect_ratio=decrease:"
        "force_divisible_by=2"
    )

    command = [
        "ffmpeg",
        "-i", input_path,
        "-vf", scale_filter,
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "23",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "+faststart",
        "-y",
        output_path,
    ]

    subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
        timeout=120,
    )

    return output_path


# THUMBNAIL

def generate_thumbnail(video_path, thumbnail_path):
    """
    Generate thumbnail from 1 second.
    """

    command = [
        "ffmpeg",
        "-i", video_path,
        "-ss", "00:00:01",
        "-frames:v", "1",
        "-y",
        thumbnail_path
    ]

    subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
        timeout=120
    )

    return thumbnail_path


# METADATA

def get_video_metadata(video_path):
    """
    Read metadata using ffprobe.
    """

    command = [
        "ffprobe",
        "-v", "quiet",
        "-print_format", "json",
        "-show_streams",
        "-show_format",
        video_path
    ]

    result = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=True,
        timeout=20
    )

    metadata = json.loads(result.stdout)

    stream = next(
        stream
        for stream in metadata["streams"]
        if stream["codec_type"] == "video"
    )

    width = stream["width"]
    height = stream["height"]
    

    duration = float(metadata["format"]["duration"])

    file_size = int(metadata["format"]["size"])

    codec = stream["codec_name"]

    fps_text = stream["r_frame_rate"]

    try:
        numerator, denominator = fps_text.split("/")
        fps = round(float(numerator) / float(denominator), 2)
    except Exception:
        fps = 0

    return {
        "width": width,
        "height": height,
        "duration": duration,
        "file_size": file_size,
        "codec": codec,
        "fps": fps,
        "aspect_ratio": round(width / height, 3)
    }



# VALIDATION

def validate_aspect_ratio(width, height, video_type):
    """Enforce strict maximum output dimensions for feed videos and Reels."""
    if width <= 0 or height <= 0:
        return False

    if video_type not in {"feed", "reel"}:
        return False

    # Landscape and square: maximum 1280 x 720.
    if width >= height:
        return width <= 1280 and height <= 720

    # Portrait: maximum 720 x 1280.
    return width <= 720 and height <= 1280


def process_video(file, username, video_type="feed"):
    """
    Complete video processing pipeline.
    """

   
    # SAVE ORIGINAL
   
    saved = save_original_video(file, username)

    folders = saved["folders"]

    original_path = saved["path"]

    
    # OUTPUT PATHS
   

    compressed_path = (
        folders["compressed"] /
        saved["filename"]
    )

    thumbnail_name = (
        Path(saved["filename"]).stem + ".jpg"
    )

    thumbnail_path = (
        folders["thumbnails"] /
        thumbnail_name
    )



    compress_video(
        original_path,
        str(compressed_path)
    )



    generate_thumbnail(
        str(compressed_path),
        str(thumbnail_path)
    )



    metadata = get_video_metadata(
        str(compressed_path)
    )
    
    print("=" * 50)
    print("Video Type :", video_type)
    print("Width      :", metadata["width"])
    print("Height     :", metadata["height"])
    print("Ratio      :", round(metadata["width"] / metadata["height"], 4))
    print("=" * 50)


    if not validate_aspect_ratio(
        metadata["width"],
        metadata["height"],
        video_type
    ):
        raise ValueError(
            "Invalid aspect ratio."
        )


    video_web_path = (
        f"/static/uploads/"
        f"{username}/videos/compressed/"
        f"{saved['filename']}"
    )

    thumbnail_web_path = (
        f"/static/uploads/"
        f"{username}/videos/thumbnails/"
        f"{thumbnail_name}"
    )


    return {

        "video": video_web_path,

        "thumbnail": thumbnail_web_path,

        "filename": saved["filename"],

        "video_type": video_type,

        "duration": metadata["duration"],

        "width": metadata["width"],

        "height": metadata["height"],

        "file_size": metadata["file_size"],

        "codec": metadata["codec"],

        "fps": metadata["fps"],

        "aspect_ratio": metadata["aspect_ratio"]

    }
