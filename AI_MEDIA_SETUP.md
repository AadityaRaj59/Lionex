# Lionex local AI-media detection

This integration uses local open-source model weights and local processing. It does not send uploaded media to a hosted inference API. Model/source downloads are one-time setup operations; do not set the AEGIS offline-ready flag until its own weights and dependencies have been warmed locally.

## What gets installed

- **Smaug AI Image Detector** (Apache-2.0) for image probabilities.
- **AEGIS** (MIT) as the dedicated fully-synthetic-video detector, enabled only when its isolated runtime and local DINOv2/timm weights are ready.
- **Encypher C2PA** for local Content Credentials verification when the package is installed. Verification telemetry is disabled; it is not an AI detector by itself.
- A PostgreSQL `media_ai_analysis` table, a background queue, a read-only status endpoint, and small badges on Dashboard, post detail, Reels, and Pulse surfaces.

Model cards and documentation:

- Smaug: https://huggingface.co/abacusai/Smaug-AI-Image-Detector
- AEGIS weights: https://huggingface.co/MusapYildiz/aegis-video-detector
- AEGIS inference code: https://github.com/MusapYildiz/ai_video_detection_benchmark
- Encypher C2PA: https://github.com/encypherai/encypher-c2pa

## 1. Apply the guarded integration

Place `install_lionex_ai_media.py` and its adjacent bundle folders in the Lionex project root, then run:

```bash
cd /mnt/c/Lionex
source venv/bin/activate
python3 install_lionex_ai_media.py
```

The installer backs up changed files outside Git under `~/.lionex-backups/`. It aborts without writing if the expected route/template markers are absent. It does not modify `.env`, `test.py`, existing posts, or old uploads.

## 2. Install the image/provenance runtime in the Lionex environment

First check what PyTorch is installed and whether CUDA is available:

```bash
python - <<'PY'
try:
    import torch
    print("PyTorch:", torch.__version__)
    print("CUDA available:", torch.cuda.is_available())
except Exception as exc:
    print("PyTorch missing:", type(exc).__name__)
PY
```

If PyTorch is missing or is the wrong build, install a build appropriate for your machine using the official selector at https://pytorch.org/get-started/locally/ . Then install the remaining packages:

```bash
python -m pip install 'sentence-transformers[image]' pillow encypher-c2pa huggingface_hub
```

This is package installation, not a paid inference service. Choose a compatible PyTorch build deliberately rather than blindly replacing a working CUDA environment.

## 3. Download weights once

From the same active Lionex venv:

```bash
python3 setup_lionex_ai_media_models.py
```

Weights/source are stored outside the Git repository by default:

```text
~/.cache/lionex-ai-media/smaug/
~/.cache/lionex-ai-media/aegis/checkpoint_best.pt
~/.cache/lionex-ai-media/aegis-source/
```

The model downloader needs network access to public source/model hosting once. Uploaded user files are not uploaded to those sites by the detection code.

## 4. Enable the dedicated AEGIS video model (recommended)

The AEGIS project was tested with Python 3.10 and PyTorch 2.5.0/torchvision 0.20.0 in its published instructions. Keep it in a separate environment to avoid changing Lionex's web-app dependencies. If Python 3.10 is installed:

```bash
python3.10 -m venv "$HOME/.venvs/lionex-aegis"
source "$HOME/.venvs/lionex-aegis/bin/activate"
python -m pip install --upgrade pip
python -m pip install torch==2.5.0 torchvision==0.20.0 --index-url https://download.pytorch.org/whl/cu121
python -m pip install -r "$HOME/.cache/lionex-ai-media/aegis-source/requirements.txt"
```

If your GPU/driver requires a different CUDA build, use the matching PyTorch selector command instead. AEGIS can use CPU mode too, but inference will be slower.

**Important offline step:** AEGIS may obtain DINOv2/timm weights during its first run. Before enabling automatic AEGIS inference, run the AEGIS CLI manually on a sample video while setting `--checkpoint "$HOME/.cache/lionex-ai-media/aegis/checkpoint_best.pt"`. Confirm it succeeds, then ensure the dependency/model caches are local. In Lionex's ignored `.env`, add these two lines using your real home path:

```dotenv
LIONEX_AEGIS_PYTHON=/home/your-linux-user/.venvs/lionex-aegis/bin/python
LIONEX_AEGIS_OFFLINE_READY=1
```

Do not set `LIONEX_AEGIS_OFFLINE_READY=1` before the required model/dependency cache is present. The integration sets Hugging Face offline flags during inference, and AEGIS is otherwise skipped; it won't silently fall back to a paid service.

## 5. Verify

```bash
python -m py_compile run.py routes/video.py routes/ai_media.py \
  services/ai_media_detector.py services/ai_media_inference.py

git diff --check
git status --short
```

Restart Lionex. Upload one image and one video, then refresh the feed or Reels page. An **AI check queued/running** badge should appear and update with the stored result. If a model isn't installed/configured, the result stays **inconclusive** rather than blocking the upload.

To resume pending jobs after a server restart, keep the app stopped and run this in the active Lionex venv, then restart the app when the queued jobs finish:

```bash
python -m services.ai_media_detector
```

## Interpretation and limitations

- `verified_ai_provenance` is used only when a valid C2PA integrity result contains an AI-generation claim. Signature trust is shown separately in evidence.
- `likely_ai_generated` is a model-threshold result, not proof. Thresholds are deliberately conservative.
- `no_ai_evidence` means no strong signal was detected, not that the media is guaranteed camera-original.
- `inconclusive` is normal when models are missing, signals conflict, or confidence is between the thresholds.
- Smaug scores sampled video frames only as supplementary evidence; it is not treated as a full-video detector. The full-video label depends on AEGIS when configured.
- Old media is not backfilled automatically. Only newly uploaded image posts and videos routed through `/upload-video` are queued. Existing posts can be backfilled later as a separate, throttled migration.
- Uploads continue even if analysis fails. No automated result should be the sole basis for punishing an account or accusing a user.
