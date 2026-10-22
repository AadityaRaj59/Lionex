"""Local inference for AI-generated media; no inference API calls are made."""
from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

LOG = logging.getLogger("lionex.ai_media.inference")
MODEL_ROOT = Path(os.getenv("LIONEX_AI_MEDIA_MODEL_DIR", Path.home() / ".cache" / "lionex-ai-media")).expanduser()
SMAUG_PATH = Path(os.getenv("LIONEX_SMAUG_MODEL_PATH", MODEL_ROOT / "smaug")).expanduser()
AEGIS_REPO = Path(os.getenv("LIONEX_AEGIS_REPO", MODEL_ROOT / "aegis-source")).expanduser()
AEGIS_CHECKPOINT = Path(os.getenv("LIONEX_AEGIS_CHECKPOINT", MODEL_ROOT / "aegis" / "checkpoint_best.pt")).expanduser()
_SMAUG_MODEL = None
_SMAUG_ERROR = None


def _load_smaug():
    global _SMAUG_MODEL, _SMAUG_ERROR
    if _SMAUG_MODEL is not None:
        return _SMAUG_MODEL
    if _SMAUG_ERROR:
        raise RuntimeError(_SMAUG_ERROR)
    if not SMAUG_PATH.is_dir() or not (SMAUG_PATH / "smaug_image_detect.py").exists():
        _SMAUG_ERROR = f"Smaug model files not found at {SMAUG_PATH}"
        raise RuntimeError(_SMAUG_ERROR)
    try:
        # Force Hugging Face clients into offline mode during inference.
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
        os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
        if str(SMAUG_PATH) not in sys.path:
            sys.path.insert(0, str(SMAUG_PATH))
        from smaug_image_detect import SmaugImageDetect
        _SMAUG_MODEL = SmaugImageDetect.from_pretrained(str(SMAUG_PATH))
        return _SMAUG_MODEL
    except Exception as exc:
        _SMAUG_ERROR = f"Smaug initialization failed: {type(exc).__name__}"
        raise RuntimeError(_SMAUG_ERROR) from exc


def _as_float(value):
    if hasattr(value, "item"):
        value = value.item()
    if isinstance(value, (list, tuple)) and value:
        value = value[0]
        if hasattr(value, "item"):
            value = value.item()
    result = float(value)
    if not 0.0 <= result <= 1.0:
        raise ValueError("detector score outside [0, 1]")
    return result


def _score_image(path: Path) -> float:
    detector = _load_smaug()
    return _as_float(detector(str(path)))


def _c2pa_report(path: Path) -> dict[str, Any]:
    """Verify embedded credentials locally. No API or remote trust lookup."""
    os.environ["ENCYPHER_C2PA_TELEMETRY"] = "off"
    try:
        from encypher_c2pa import verify
    except Exception:
        return {"status": "unavailable", "reason": "encypher_c2pa_not_installed"}
    try:
        report = verify(str(path), telemetry=False)
        if not isinstance(report, dict):
            return {"status": "unavailable", "reason": "unexpected_report_format"}
        integrity = str(report.get("integrity", "unknown")).lower()
        signature = str(report.get("signature", "unknown")).lower()
        searchable = json.dumps(report, ensure_ascii=False, default=str).lower()
        ai_markers = (
            "trainedalgorithmicmedia",
            "generativealgorithmicmedia",
            "ai_generated",
            "ai-generated",
            "texttoimage",
            "text-to-image",
            "generativeai",
        )
        ai_claim = any(marker in searchable for marker in ai_markers)
        trust_status = str((report.get("trust") or {}).get("status", "unknown")).lower() if isinstance(report.get("trust"), dict) else "unknown"
        signature_valid = signature in {"valid", "verified"}
        cryptographically_valid_claim = bool(ai_claim and integrity == "valid" and signature_valid)
        trust_accepted = trust_status in {"trusted", "valid", "verified", "trusted_signer", "trusted signer"}
        return {
            "status": "valid_credentials" if integrity == "valid" else ("invalid_or_untrusted" if integrity in {"invalid", "failed", "error"} else "no_valid_credentials"),
            "integrity": integrity,
            "signature": signature,
            "ai_generation_claim": cryptographically_valid_claim,
            "trusted_ai_generation_claim": bool(cryptographically_valid_claim and trust_accepted),
            "trust_status": trust_status,
        }
    except Exception as exc:
        return {"status": "unavailable", "reason": type(exc).__name__}


def _metadata_hints(path: Path, media_type: str) -> list[str]:
    hints: list[str] = []
    try:
        if media_type == "image":
            from PIL import Image
            with Image.open(path) as image:
                software = str(image.info.get("Software", ""))
                exif = image.getexif()
                if not software and exif:
                    software = str(exif.get(305, ""))
                value = software.lower()
                known = ("midjourney", "stable diffusion", "comfyui", "automatic1111", "fooocus", "dall-e", "dalle", "openai", "firefly", "generative", "flux", "imagen")
                if any(word in value for word in known):
                    hints.append("generator_name_in_metadata")
    except Exception:
        pass
    return hints


def _sample_video_frames(path: Path, output_dir: Path, max_frames: int = 8) -> list[Path]:
    ffprobe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True, timeout=20, check=True,
    )
    duration = max(float(ffprobe.stdout.strip() or "0"), 1.0)
    interval = max(duration / max_frames, 1.0)
    output_pattern = output_dir / "frame_%02d.jpg"
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(path),
         "-vf", f"fps=1/{interval:.5f},scale=528:528:force_original_aspect_ratio=decrease",
         "-frames:v", str(max_frames), "-q:v", "3", "-y", str(output_pattern)],
        capture_output=True, text=True, timeout=90, check=True,
    )
    return sorted(output_dir.glob("frame_*.jpg"))[:max_frames]


def _find_numeric_key(payload: Any, key_names: set[str]):
    if isinstance(payload, dict):
        for key, value in payload.items():
            if str(key).lower() in key_names:
                try:
                    return _as_float(value)
                except Exception:
                    pass
        for value in payload.values():
            found = _find_numeric_key(value, key_names)
            if found is not None:
                return found
    elif isinstance(payload, list):
        for value in payload:
            found = _find_numeric_key(value, key_names)
            if found is not None:
                return found
    return None


def _score_aegis(path: Path) -> dict[str, Any]:
    """Run the locally downloaded AEGIS CLI if its source and weights are ready."""
    script = AEGIS_REPO / "src" / "branches" / "inference.py"
    default_aegis_python = Path.home() / ".venvs" / "lionex-aegis" / "bin" / "python"
    python = os.getenv("LIONEX_AEGIS_PYTHON", str(default_aegis_python if default_aegis_python.is_file() else sys.executable))
    # Do not run AEGIS until the caller confirms its DINOv2/timm dependencies
    # are already cached locally. This prevents an inference-time model download.
    if os.getenv("LIONEX_AEGIS_OFFLINE_READY", "0") != "1":
        return {"status": "not_configured", "reason": "set_LIONEX_AEGIS_OFFLINE_READY_after_local_warmup"}
    if not script.is_file() or not AEGIS_CHECKPOINT.is_file():
        return {"status": "not_configured"}
    with tempfile.TemporaryDirectory(prefix="lionex-aegis-") as temp:
        output = Path(temp) / "result.json"
        env = os.environ.copy()
        env["HF_HUB_OFFLINE"] = "1"
        env["TRANSFORMERS_OFFLINE"] = "1"
        env["HF_HUB_DISABLE_TELEMETRY"] = "1"
        env["ENCYPHER_C2PA_TELEMETRY"] = "off"
        env.setdefault("TORCH_HOME", str(MODEL_ROOT / "torch-cache"))
        try:
            run = subprocess.run(
                [python, str(script), "--video", str(path), "--checkpoint", str(AEGIS_CHECKPOINT), "--output_json", str(output), "--device", "auto"],
                cwd=str(script.parent), env=env, capture_output=True, text=True, timeout=240,
            )
            if run.returncode != 0 or not output.is_file():
                LOG.warning("Local AEGIS run unavailable (return code %s)", run.returncode)
                return {"status": "unavailable", "reason": "aegis_inference_failed"}
            payload = json.loads(output.read_text(encoding="utf-8"))
            score = _find_numeric_key(payload, {"ai_probability", "ai_prob", "probability_ai"})
            if score is None:
                return {"status": "unavailable", "reason": "aegis_score_missing"}
            return {"status": "available", "ai_probability": score}
        except Exception as exc:
            LOG.warning("Local AEGIS analysis unavailable: %s", type(exc).__name__)
            return {"status": "unavailable", "reason": type(exc).__name__}


def analyze_media_file(path: str | Path, media_type: str) -> dict[str, Any]:
    """Analyze an uploaded image/video using local detectors only."""
    path = Path(path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError("media file not found")
    if media_type not in {"image", "video"}:
        raise ValueError("unsupported media type")

    provenance = _c2pa_report(path)
    metadata_hints = _metadata_hints(path, media_type)
    evidence: dict[str, Any] = {
        "version": 1,
        "media_type": media_type,
        "provenance": provenance,
        "metadata_hints": metadata_hints,
        "detectors": {},
        "notice": "Automated detector results are probabilistic evidence, not proof.",
    }

    if provenance.get("trusted_ai_generation_claim"):
        evidence["label"] = "verified_ai_provenance"
        evidence["confidence"] = None
        evidence["method"] = "valid_and_trusted_c2pa_ai_generation_claim"
        return evidence
    if provenance.get("ai_generation_claim"):
        evidence["provenance_warning"] = "ai_generation_claim_signature_valid_but_signer_trust_not_established"

    if media_type == "image":
        try:
            score = _score_image(path)
            evidence["detectors"]["smaug_ai_image_detector"] = {"status": "available", "ai_probability": score}
            if score >= 0.72:
                label = "likely_ai_generated"
            elif score <= 0.28:
                label = "no_ai_evidence"
            else:
                label = "inconclusive"
            confidence = score if label == "likely_ai_generated" else (1.0 - score if label == "no_ai_evidence" else None)
        except Exception as exc:
            evidence["detectors"]["smaug_ai_image_detector"] = {"status": "unavailable", "reason": type(exc).__name__}
            label, confidence = "inconclusive", None
        if (metadata_hints or provenance.get("ai_generation_claim")) and label == "no_ai_evidence":
            # Metadata can be edited and signer trust can be unknown, so conflicting evidence stays inconclusive.
            label, confidence = "inconclusive", None
        evidence["label"] = label
        evidence["confidence"] = confidence
        evidence["method"] = "smaug_image_classifier"
        return evidence

    frame_scores: list[float] = []
    try:
        with tempfile.TemporaryDirectory(prefix="lionex-video-frames-") as temp:
            frames = _sample_video_frames(path, Path(temp), max_frames=8)
            for frame in frames:
                try:
                    frame_scores.append(_score_image(frame))
                except Exception as exc:
                    evidence["detectors"]["smaug_video_frames"] = {"status": "unavailable", "reason": type(exc).__name__}
                    frame_scores = []
                    break
    except Exception as exc:
        evidence["detectors"]["frame_sampling"] = {"status": "unavailable", "reason": type(exc).__name__}

    if frame_scores:
        evidence["detectors"]["smaug_video_frames"] = {
            "status": "available",
            "sample_count": len(frame_scores),
            "mean_frame_ai_probability": round(sum(frame_scores) / len(frame_scores), 4),
            "high_score_frame_fraction": round(sum(score >= 0.72 for score in frame_scores) / len(frame_scores), 4),
            "note": "Frame scores are supporting evidence only; Smaug is an image detector, not a video detector.",
        }

    aegis = _score_aegis(path)
    evidence["detectors"]["aegis_video_detector"] = aegis
    score = aegis.get("ai_probability") if aegis.get("status") == "available" else None
    if score is not None and score >= 0.72:
        label, confidence = "likely_ai_generated", score
    elif score is not None and score <= 0.28:
        label, confidence = "no_ai_evidence", 1.0 - score
        if provenance.get("ai_generation_claim"):
            label, confidence = "inconclusive", None
    else:
        # Do not turn frame-level scores into a confident full-video verdict.
        label, confidence = "inconclusive", None
    evidence["label"] = label
    evidence["confidence"] = confidence
    evidence["method"] = "aegis_video_detector" if score is not None else "provenance_and_sampled_frames"
    return evidence
