#!/usr/bin/env python3
"""One-time model/source download for Lionex local AI media detection.

Downloads open-source weights into ~/.cache/lionex-ai-media. Inference is
configured separately and should run offline after dependency/model warm-up.
"""
from __future__ import annotations
import argparse
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(os.getenv("LIONEX_AI_MEDIA_MODEL_DIR", Path.home() / ".cache" / "lionex-ai-media")).expanduser()
SMAUG_DIR = Path(os.getenv("LIONEX_SMAUG_MODEL_PATH", ROOT / "smaug")).expanduser()
AEGIS_REPO = Path(os.getenv("LIONEX_AEGIS_REPO", ROOT / "aegis-source")).expanduser()
AEGIS_WEIGHTS = Path(os.getenv("LIONEX_AEGIS_CHECKPOINT", ROOT / "aegis" / "checkpoint_best.pt")).expanduser()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-aegis-source", action="store_true", help="download model weights but do not clone AEGIS inference code")
    args = parser.parse_args()
    if importlib.util.find_spec("huggingface_hub") is None:
        print("Missing dependency: huggingface_hub")
        print(f"Install it in your Lionex venv: {sys.executable} -m pip install huggingface_hub")
        return 2

    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    from huggingface_hub import hf_hub_download, snapshot_download

    ROOT.mkdir(parents=True, exist_ok=True)
    print(f"Model cache: {ROOT}")
    print("Downloading Smaug AI image detector (Apache-2.0)...")
    snapshot_download(
        repo_id="abacusai/Smaug-AI-Image-Detector",
        local_dir=str(SMAUG_DIR),
        ignore_patterns=["*.md", "*.png", "*.jpg", "*.jpeg", "*.webp", "*.gif"],
    )
    if not (SMAUG_DIR / "smaug_image_detect.py").is_file():
        raise RuntimeError(f"Smaug code file not found in downloaded model folder: {SMAUG_DIR}")
    print(f"Smaug model ready: {SMAUG_DIR}")

    print("Downloading AEGIS AI-generated-video checkpoint (MIT)...")
    AEGIS_WEIGHTS.parent.mkdir(parents=True, exist_ok=True)
    hf_hub_download(
        repo_id="MusapYildiz/aegis-video-detector",
        filename="checkpoint_best.pt",
        local_dir=str(AEGIS_WEIGHTS.parent),
    )
    # Hugging Face returns its materialized path; copy to the canonical location if needed.
    if not AEGIS_WEIGHTS.exists():
        cached = AEGIS_WEIGHTS.parent / "checkpoint_best.pt"
        if cached.exists() and cached.resolve() != AEGIS_WEIGHTS.resolve():
            shutil.copy2(cached, AEGIS_WEIGHTS)
    if not AEGIS_WEIGHTS.is_file():
        raise RuntimeError(f"AEGIS checkpoint not found at {AEGIS_WEIGHTS}")
    print(f"AEGIS checkpoint ready: {AEGIS_WEIGHTS}")

    if not args.skip_aegis_source:
        if not AEGIS_REPO.exists():
            git = shutil.which("git")
            if not git:
                raise RuntimeError("git is required to obtain AEGIS inference code. Re-run with --skip-aegis-source or install git.")
            subprocess.run([git, "clone", "--depth", "1", "https://github.com/MusapYildiz/ai_video_detection_benchmark.git", str(AEGIS_REPO)], check=True)
        if not (AEGIS_REPO / "src" / "branches" / "inference.py").is_file():
            raise RuntimeError(f"AEGIS inference.py not found in {AEGIS_REPO}; remove/fix that directory and retry.")
        print(f"AEGIS source ready: {AEGIS_REPO}")

    missing = []
    for module, package in [("torch", "torch"), ("sentence_transformers", "sentence-transformers[image]"), ("PIL", "pillow"), ("encypher_c2pa", "encypher-c2pa")]:
        if importlib.util.find_spec(module) is None:
            missing.append(package)
    if missing:
        print("\nThe model files were downloaded, but the current Lionex venv lacks these runtime packages:")
        print("  " + " ".join(missing))
        print("Install the appropriate PyTorch build for your local GPU first, then install:")
        print(f"  {sys.executable} -m pip install 'sentence-transformers[image]' pillow encypher-c2pa")
    else:
        print("\nCore runtime packages appear installed. Restart Lionex after the integration patch is applied.")

    print("\nAEGIS is intentionally not launched until its Python dependencies and DINOv2 weights are cached locally.")
    print("See AI_MEDIA_SETUP.md for the separate AEGIS environment and the offline-ready flag.")
    print("No uploaded media is sent to any inference API by this bundle.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
