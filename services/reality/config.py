"""Lionex Reality settings, read from the environment.

Kept separate from config/settings.py so the existing configuration file is
not modified. Every value has a safe default.
"""

import os
from dataclasses import dataclass
from pathlib import Path


def _int(name, default, low, high):
    try:
        value = int(os.getenv(name, default))
    except (TypeError, ValueError):
        value = default
    return max(low, min(value, high))


def _bool(name, default):
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class RealitySettings:
    storage_root: Path
    max_image_mb: int
    max_video_mb: int
    max_images_per_upload: int
    max_video_seconds: int
    min_video_seconds: int
    min_images_for_reconstruction: int
    max_frames: int
    require_malware_scan: bool
    client_token_ttl_seconds: int
    download_url_ttl_seconds: int
    worker_poll_seconds: int
    job_timeout_minutes: int
    max_active_jobs_per_user: int
    max_projects_per_user: int


def load_settings(instance_path):
    default_root = Path(instance_path) / "reality"
    return RealitySettings(
        storage_root=Path(os.getenv("REALITY_STORAGE_ROOT", str(default_root))).expanduser(),
        max_image_mb=_int("REALITY_MAX_IMAGE_MB", 25, 1, 200),
        max_video_mb=_int("REALITY_MAX_VIDEO_MB", 300, 1, 4096),
        max_images_per_upload=_int("REALITY_MAX_IMAGES_PER_UPLOAD", 60, 1, 500),
        max_video_seconds=_int("REALITY_MAX_VIDEO_SECONDS", 180, 5, 3600),
        min_video_seconds=_int("REALITY_MIN_VIDEO_SECONDS", 5, 1, 120),
        min_images_for_reconstruction=_int("REALITY_MIN_IMAGES", 12, 2, 500),
        max_frames=_int("REALITY_MAX_FRAMES", 150, 10, 1000),
        # Fail closed, like the existing chat attachment upload path.
        require_malware_scan=_bool("REALITY_REQUIRE_MALWARE_SCAN", True),
        client_token_ttl_seconds=_int("REALITY_CLIENT_TOKEN_TTL", 3600, 60, 86400),
        download_url_ttl_seconds=_int("REALITY_DOWNLOAD_URL_TTL", 900, 30, 86400),
        worker_poll_seconds=_int("REALITY_WORKER_POLL_SECONDS", 5, 1, 300),
        job_timeout_minutes=_int("REALITY_JOB_TIMEOUT_MINUTES", 120, 5, 1440),
        max_active_jobs_per_user=_int("REALITY_MAX_ACTIVE_JOBS", 3, 1, 50),
        max_projects_per_user=_int("REALITY_MAX_PROJECTS", 100, 1, 10000),
    )
