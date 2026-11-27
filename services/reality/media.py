"""Media validation and pre-processing for Reality reconstruction.

Everything here runs locally (Pillow + the ffmpeg binary that ships with the
existing imageio-ffmpeg dependency). It inspects and prepares capture data;
it does not reconstruct 3D geometry — that is the provider's job.

All inputs are untrusted: formats are detected from file content, image
decoding is bounded, and ffmpeg runs with fixed arguments and a timeout.
"""

import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image, ImageFilter, ImageOps, UnidentifiedImageError

# Guard against decompression bombs (about 80 MP).
Image.MAX_IMAGE_PIXELS = 80_000_000

IMAGE_FORMATS = {"JPEG": ("image/jpeg", "jpg"), "PNG": ("image/png", "png"), "WEBP": ("image/webp", "webp")}
MIN_IMAGE_SIDE = 640
SHARPNESS_WARN = 60.0       # edge-variance below this is likely blurry
DUPLICATE_HAMMING = 5       # dHash distance treated as a near-duplicate

FFMPEG_TIMEOUT = 300


class MediaError(Exception):
    """Raised with a user-safe message when media is rejected."""


@dataclass
class ImageInfo:
    mime_type: str
    extension: str
    width: int
    height: int
    sharpness: float
    dhash: int
    warnings: list = field(default_factory=list)


@dataclass
class VideoInfo:
    mime_type: str
    extension: str
    duration_seconds: float
    width: int | None
    height: int | None


# ---------------------------------------------------------------- images

def _sharpness(gray):
    edges = gray.filter(ImageFilter.FIND_EDGES)
    histogram = edges.histogram()
    count = sum(histogram) or 1
    mean = sum(i * n for i, n in enumerate(histogram)) / count
    return sum(((i - mean) ** 2) * n for i, n in enumerate(histogram)) / count


def _dhash(gray, size=8):
    small = gray.resize((size + 1, size), Image.Resampling.LANCZOS)
    pixels = list(small.getdata())
    value = 0
    for row in range(size):
        for col in range(size):
            left = pixels[row * (size + 1) + col]
            right = pixels[row * (size + 1) + col + 1]
            value = (value << 1) | (1 if left > right else 0)
    return value


def hamming(a, b):
    return bin(a ^ b).count("1")


def inspect_image(path):
    """Validate an image file by content and measure basic capture quality."""
    try:
        with Image.open(path) as probe:
            probe.verify()
        with Image.open(path) as img:
            fmt = img.format
            if fmt not in IMAGE_FORMATS:
                raise MediaError("Only JPEG, PNG and WebP images are supported.")
            img = ImageOps.exif_transpose(img)
            width, height = img.size
            gray = img.convert("L")
            gray.thumbnail((512, 512))
            sharp = _sharpness(gray)
            dh = _dhash(gray)
    except MediaError:
        raise
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, SyntaxError, ValueError):
        raise MediaError("The file is not a readable image.")

    mime, ext = IMAGE_FORMATS[fmt]
    warnings = []
    if min(width, height) < MIN_IMAGE_SIDE:
        warnings.append(f"Low resolution ({width}x{height}); at least {MIN_IMAGE_SIDE}px on the short side is recommended.")
    if sharp < SHARPNESS_WARN:
        warnings.append("Image looks blurry; sharp photos reconstruct far better.")
    return ImageInfo(mime, ext, width, height, round(sharp, 1), dh, warnings)


def assess_image_set(infos, minimum):
    """Coverage/quality report for a set of capture photos.

    This is a capture-quality heuristic, not a geometric coverage
    measurement: it counts usable, non-duplicate, reasonably sharp views.
    """
    unique, duplicates = [], 0
    for info in infos:
        if any(hamming(info.dhash, other.dhash) <= DUPLICATE_HAMMING for other in unique):
            duplicates += 1
        else:
            unique.append(info)
    sharp = [i for i in unique if i.sharpness >= SHARPNESS_WARN]
    issues = []
    if len(sharp) < minimum:
        issues.append(
            f"{len(sharp)} distinct sharp photos found; at least {minimum} overlapping photos "
            "from different positions are needed."
        )
    if duplicates:
        issues.append(f"{duplicates} near-duplicate photo(s) will add little information.")
    return {
        "total": len(infos),
        "distinct": len(unique),
        "distinct_sharp": len(sharp),
        "near_duplicates": duplicates,
        "minimum_required": minimum,
        "ready": len(sharp) >= minimum,
        "issues": issues,
        "method": "heuristic: perceptual-hash de-duplication + edge-variance sharpness",
    }


# ---------------------------------------------------------------- video

def _ffmpeg():
    import imageio_ffmpeg  # existing dependency
    return imageio_ffmpeg.get_ffmpeg_exe()


def sniff_video(path):
    """Detect MP4/MOV by the ISO-BMFF 'ftyp' box, not by extension."""
    with open(path, "rb") as handle:
        header = handle.read(12)
    if len(header) < 12 or header[4:8] != b"ftyp":
        raise MediaError("Only MP4 and MOV videos are supported.")
    brand = header[8:12]
    if brand == b"qt  ":
        return "video/quicktime", "mov"
    return "video/mp4", "mp4"


_DURATION = re.compile(r"Duration:\s*(\d+):(\d{2}):(\d{2}(?:\.\d+)?)")
_RESOLUTION = re.compile(r"Video:.*?(\d{2,5})x(\d{2,5})")


def probe_video(path):
    mime, ext = sniff_video(path)
    try:
        result = subprocess.run(
            [_ffmpeg(), "-hide_banner", "-nostdin", "-i", str(path)],
            capture_output=True, text=True, timeout=60, errors="replace",
        )
    except subprocess.TimeoutExpired:
        raise MediaError("The video could not be analysed in time.")
    text = result.stderr
    match = _DURATION.search(text)
    if not match:
        raise MediaError("The video is not readable.")
    hours, minutes, seconds = match.groups()
    duration = int(hours) * 3600 + int(minutes) * 60 + float(seconds)
    res = _RESOLUTION.search(text)
    width, height = (int(res.group(1)), int(res.group(2))) if res else (None, None)
    return VideoInfo(mime, ext, round(duration, 3), width, height)


def extract_frames(video_path, out_dir, duration_seconds, max_frames):
    """Extract evenly spaced frames (at most 2 fps, at most max_frames)."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    fps = min(2.0, max_frames / max(duration_seconds, 0.1))
    command = [
        _ffmpeg(), "-hide_banner", "-nostdin", "-loglevel", "error",
        "-i", str(video_path),
        "-vf", f"fps={fps:.4f},scale='min(1920,iw)':-2",
        "-frames:v", str(max_frames),
        "-q:v", "2",
        str(out_dir / "frame_%05d.jpg"),
    ]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=FFMPEG_TIMEOUT, errors="replace")
    except subprocess.TimeoutExpired:
        raise MediaError("Frame extraction timed out.")
    if result.returncode != 0:
        raise MediaError("Frames could not be extracted from the video.")
    return sorted(out_dir.glob("frame_*.jpg"))


def select_frames(frame_paths):
    """Drop near-duplicate and blurry frames. Returns (kept, infos, report)."""
    kept, infos = [], []
    duplicates = blurry = 0
    for path in frame_paths:
        info = inspect_image(path)
        if info.sharpness < SHARPNESS_WARN:
            blurry += 1
            continue
        if any(hamming(info.dhash, other.dhash) <= DUPLICATE_HAMMING for other in infos):
            duplicates += 1
            continue
        kept.append(path)
        infos.append(info)
    return kept, infos, {
        "extracted": len(frame_paths),
        "kept": len(kept),
        "dropped_duplicates": duplicates,
        "dropped_blurry": blurry,
    }
