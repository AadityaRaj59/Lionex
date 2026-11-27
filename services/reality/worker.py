"""Background worker for Reality reconstruction jobs.

Lifecycle of a job:

    queued -> preprocessing -> (local validation, frame extraction, coverage)
           -> blocked        (no provider configured: honest terminal state)
           -> failed         (capture not usable, provider error, timeout)
           -> submitted -> processing -> succeeded (outputs stored, scene revision added)
    any active state -> cancelled (user request, checked at every step)

One step runs per claim, in short transactions, so many jobs can share
workers and a restart never loses state. Transient errors are retried with
backoff up to max_attempts; usage reservations are always settled.
"""

import logging
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from services.reality import media, runtime, store
from services.reality.providers import provider_by_name, provider_for
from services.reality.providers.base import (
    OUTPUT_KINDS, ProviderError, ProviderTransientError, download_output, identify_model_file,
    safe_extract_zip,
)
from services.reality.storage import new_public_id
from utils.database import get_db

logger = logging.getLogger("lionex.reality.worker")

MAX_OUTPUT_BYTES = 2 * 1024 ** 3
POLL_INTERVAL = timedelta(seconds=15)


def _now():
    return datetime.now(timezone.utc)


def _cancelled(job_id):
    with get_db() as conn:
        row = conn.execute("SELECT cancel_requested FROM reality_jobs WHERE id = %s", (job_id,)).fetchone()
    return bool(row and row["cancel_requested"])


def _finish(job_id, status, code=None, message=None, report=None):
    with get_db() as conn:
        store.finish_job(conn, job_id, status, code, message, report)


def _update(job_id, **fields):
    with get_db() as conn:
        store.update_job(conn, job_id, **fields)


# ------------------------------------------------------------ preprocessing

def _preprocess(job):
    settings, storage = runtime.settings(), runtime.storage()
    report = {"stage": "preprocessing"}
    with get_db() as conn:
        if job["job_type"] == "image_reconstruction":
            assets = store.list_assets(conn, job["project_id"], kinds=["source_image"])
        else:
            assets = store.list_assets(conn, job["project_id"], kinds=["source_video"])
    selected = [a for a in assets if a["public_id"] in set(job["input"].get("asset_ids", []))]
    if not selected:
        return None, {**report, "issues": ["The source files for this job no longer exist."]}

    if job["job_type"] == "image_reconstruction":
        infos = [media.ImageInfo(a["mime_type"], "", a["width"] or 0, a["height"] or 0,
                                 float(a["metadata"].get("sharpness", 0)),
                                 int(a["metadata"].get("dhash", "0"), 16), [])
                 for a in selected]
        coverage = media.assess_image_set(infos, settings.min_images_for_reconstruction)
        paths = [storage.path_for(a["storage_key"]) for a in selected]
        return (paths if coverage["ready"] else None), {**report, "coverage": coverage}

    # video: extract, de-duplicate, store kept frames as assets.
    # A retried job first retires the frames of its earlier attempt.
    video = selected[0]
    with get_db() as conn:
        conn.execute("UPDATE reality_assets SET deleted_at = NOW() WHERE source_job_id = %s "
                     "AND kind = 'frame' AND deleted_at IS NULL", (job["id"],))
    workdir = storage.make_workdir("frames-")
    try:
        frames = media.extract_frames(storage.path_for(video["storage_key"]), workdir,
                                      video["duration_seconds"] or 1, settings.max_frames)
        kept, infos, frame_report = media.select_frames(frames)
        coverage = media.assess_image_set(infos, settings.min_images_for_reconstruction)
        project_public_id = video["storage_key"].split("/", 1)[0]
        stored = []
        with get_db() as conn:
            for path, info in zip(kept, infos):
                asset_public_id = new_public_id("ast")
                key = storage.build_key(project_public_id, "frame", asset_public_id, "jpg")
                size, digest = storage.save_file(path, key, 50 * 1024 * 1024)
                store.add_asset(conn, job["project_id"], job["owner"], "frame", key, "image/jpeg",
                                size, digest, width=info.width, height=info.height,
                                source_job_id=job["id"], public_id=asset_public_id,
                                metadata={"sharpness": info.sharpness, "dhash": f"{info.dhash:016x}"})
                stored.append(storage.path_for(key))
    finally:
        storage.remove_workdir(workdir)
    return (stored if coverage["ready"] else None), {**report, "frames": frame_report, "coverage": coverage}


# ----------------------------------------------------------------- outputs

def _store_outputs(job, provider, outputs):
    storage = runtime.storage()
    workdir = storage.make_workdir("out-")
    stored = []
    try:
        files = []
        for index, output in enumerate(outputs):
            if output.kind not in OUTPUT_KINDS:
                raise ProviderError(f"Unknown output kind '{output.kind}'.")
            if output.url:
                local = download_output(provider, output.url, workdir / f"out_{index}", MAX_OUTPUT_BYTES)
            elif output.local_path:
                local = Path(output.local_path)
            else:
                raise ProviderError("Provider output has no content.")
            if output.filename.lower().endswith(".zip"):
                for extracted in safe_extract_zip(local, workdir / f"zip_{index}"):
                    files.append((output.kind, extracted))
            else:
                files.append((output.kind, local))

        with get_db() as conn:
            project = conn.execute("SELECT public_id FROM reality_projects WHERE id = %s",
                                   (job["project_id"],)).fetchone()
            for declared_kind, path in files:
                try:
                    _, mime, ext = identify_model_file(path)
                except ProviderError:
                    continue  # ignore textures/metadata we do not use yet
                asset_public_id = new_public_id("ast")
                key = storage.build_key(project["public_id"], declared_kind, asset_public_id, ext)
                size, digest = storage.save_file(path, key, MAX_OUTPUT_BYTES)
                store.add_asset(conn, job["project_id"], job["owner"], declared_kind, key, mime,
                                size, digest, source_job_id=job["id"], public_id=asset_public_id,
                                metadata={"provider": provider.name})
                stored.append((declared_kind, asset_public_id))
    finally:
        storage.remove_workdir(workdir)
    if not stored:
        raise ProviderError("Provider returned no usable 3D output.")
    return stored


def _attach_environment(job, stored):
    mesh = next((a for k, a in stored if k == "mesh"), None)
    splat = next((a for k, a in stored if k == "gaussian_splat"), None)
    representation = "hybrid" if (mesh and splat) else ("mesh" if mesh else "gaussian_splat")
    with get_db() as conn:
        project = conn.execute("SELECT public_id, owner FROM reality_projects WHERE id = %s",
                               (job["project_id"],)).fetchone()
        store.commit_revision(
            conn, project["owner"], project["public_id"], None, [], "reconstruction",
            f"Reconstructed environment ({representation})",
            environment={"representation": representation, "mesh_asset_id": mesh,
                         "splat_asset_id": splat, "source_job_id": job["public_id"]},
        )


# -------------------------------------------------------------------- steps

def _step(job):
    settings = runtime.settings()
    job_id = job["id"]

    if job["cancel_requested"]:
        provider = provider_by_name(job["provider"]) if job["provider"] else None
        if provider and job["provider_job_id"]:
            try:
                provider.cancel(job["provider_job_id"])
            except Exception:
                logger.warning("Reality job %s: provider cancel failed", job["public_id"])
        _finish(job_id, "cancelled", "cancelled", "Cancelled by user.")
        return

    if job["created_at"] < _now() - timedelta(minutes=settings.job_timeout_minutes):
        _finish(job_id, "failed", "timeout", "The job took longer than the allowed time.")
        return

    if job["status"] in ("queued", "preprocessing"):
        _update(job_id, status="preprocessing", stage="validating capture", progress=5)
        inputs, report = _preprocess(job)
        if _cancelled(job_id):
            _finish(job_id, "cancelled", "cancelled", "Cancelled by user.", report)
            return
        if inputs is None:
            _finish(job_id, "failed", "insufficient_capture",
                    "The capture is not good enough to reconstruct. See the report for details.", report)
            return
        provider = provider_for(job["job_type"])
        if provider is None:
            _finish(job_id, "blocked", "provider_not_configured",
                    "Capture validated, but no reconstruction provider is configured yet. "
                    "This integration is pending.", report)
            return
        provider_job_id = provider.submit(job["job_type"], inputs, job["input"].get("options", {}))
        _update(job_id, status="submitted", stage="submitted to provider", progress=25,
                provider=provider.name, provider_job_id=str(provider_job_id)[:200],
                report=report, next_poll_at=_now() + POLL_INTERVAL, locked_at=None)
        return

    # submitted / processing: poll the provider
    provider = provider_by_name(job["provider"])
    if provider is None:
        _finish(job_id, "failed", "provider_removed", "The provider for this job is no longer configured.")
        return
    status = provider.poll(job["provider_job_id"])
    if status.state == "processing":
        progress = max(25, min(95, 25 + int(status.progress * 0.7)))
        _update(job_id, status="processing", stage="reconstructing", progress=progress,
                next_poll_at=_now() + POLL_INTERVAL, locked_at=None)
        return
    if status.state == "failed":
        _finish(job_id, "failed", "provider_failed", status.error or "The provider reported a failure.")
        return
    if status.state != "succeeded":
        raise ProviderError(f"Unknown provider state '{status.state}'.")
    _update(job_id, stage="storing outputs", progress=96)
    stored = _store_outputs(job, provider, status.outputs)
    _attach_environment(job, stored)
    report = dict(job["report"] or {})
    report["outputs"] = [{"kind": k, "asset_id": a} for k, a in stored]
    _finish(job_id, "succeeded", report=report)


def run_once():
    """Claim and advance one job. Returns True if a job was processed."""
    with get_db() as conn:
        job = store.claim_next_job(conn)
    if job is None:
        return False
    try:
        _step(job)
    except ProviderTransientError as error:
        if job["attempts"] >= job["max_attempts"]:
            _finish(job["id"], "failed", "provider_unavailable", str(error))
        else:
            backoff = timedelta(seconds=30 * (2 ** (job["attempts"] - 1)))
            # Before submission the whole step re-runs (preprocessing is
            # idempotent); after submission only the poll is retried.
            retry_status = "processing" if job["status"] in ("submitted", "processing") else "queued"
            _update(job["id"], status=retry_status, next_poll_at=_now() + backoff, locked_at=None,
                    stage=f"retrying after a temporary error (attempt {job['attempts']})")
    except (ProviderError, media.MediaError) as error:
        _finish(job["id"], "failed", "processing_error", str(error))
    except Exception:
        logger.exception("Reality job %s crashed", job["public_id"])
        _finish(job["id"], "failed", "internal_error", "An internal error stopped this job.")
    return True


def reality_worker():
    """Daemon-thread loop, started from wsgi.py when ENABLE_REALITY_WORKER is on."""
    logger.info("Lionex Reality worker started")
    while True:
        try:
            if not runtime.enabled():
                time.sleep(30)
                continue
            if not run_once():
                time.sleep(runtime.settings().worker_poll_seconds)
        except Exception:
            logger.exception("Reality worker loop error")
            time.sleep(10)
