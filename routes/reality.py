"""Lionex Reality — pages and APIs.

Two blueprints:

reality_bp         /reality/...             browser: Flask session + CSRF (X-CSRFToken)
reality_client_bp  /reality/api/client/...  Unity: short-lived Bearer token, CSRF-exempt
                   /reality/files/<token>   signed, expiring asset download links

Ownership: every lookup filters on the session (or token) owner. Another
user's project, job or asset answers 404, exactly like a missing one.
"""

import logging
from functools import wraps

from flask import (
    Blueprint, abort, current_app, jsonify, redirect, render_template, request,
    send_file, session, url_for,
)
from flask_limiter.util import get_remote_address

from extensions import limiter
from services.reality import catalog, media, pairing, redesign, runtime, store, tokens
from services.reality import export as exporter
from services.reality import scene as scene_ops
from services.reality.providers import available as available_providers
from services.reality.storage import StorageError, new_public_id
from utils.database import get_db

logger = logging.getLogger("lionex.reality")

reality_bp = Blueprint("reality", __name__, url_prefix="/reality")
reality_client_bp = Blueprint("reality_client", __name__, url_prefix="/reality")

TITLE_MAX = 120
DESCRIPTION_MAX = 2000


# ---------------------------------------------------------------- helpers

def _error(message, status, code=None, **extra):
    body = {"success": False, "error": message, "code": code or "error"}
    body.update(extra)
    return jsonify(body), status


def _user_key():
    return "reality:" + (session.get("user") or get_remote_address())


def api_login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "user" not in session:
            return _error("Login required.", 401, "login_required")
        if not runtime.enabled():
            return _error("Lionex Reality is temporarily unavailable.", 503, "reality_unavailable")
        return view(*args, **kwargs)
    return wrapper


def _json_body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def _clean_text(value, limit, field, required=False):
    value = (value or "").strip() if isinstance(value, str) else ""
    if required and not value:
        raise ValueError(f"{field} is required.")
    if len(value) > limit:
        raise ValueError(f"{field} must be at most {limit} characters.")
    return value


def _iso(value):
    return value.isoformat() if value else None


def _download_url(owner, asset_public_id):
    token = tokens.issue_download_token(current_app.secret_key, owner, asset_public_id)
    return url_for("reality_client.signed_file", token=token, _external=False)


def project_json(row):
    return {
        "id": row["public_id"], "title": row["title"], "description": row["description"],
        "space_type": row["space_type"], "status": row["status"],
        "current_revision_id": row["current_revision_id"],
        "revision_number": row.get("revision_number"),
        "source_count": row.get("source_count"),
        "created_at": _iso(row["created_at"]), "updated_at": _iso(row["updated_at"]),
        "archived": row["archived_at"] is not None,
    }


def asset_json(row, owner):
    return {
        "id": row["public_id"], "kind": row["kind"], "mime_type": row["mime_type"],
        "original_name": row["original_name"], "bytes": row["file_size"],
        "width": row["width"], "height": row["height"],
        "duration_seconds": row["duration_seconds"],
        "warnings": (row["metadata"] or {}).get("warnings", []),
        "created_at": _iso(row["created_at"]),
        "download_url": _download_url(owner, row["public_id"]),
    }


def job_json(row):
    return {
        "id": row["public_id"], "type": row["job_type"], "status": row["status"],
        "stage": row["stage"], "progress": row["progress"], "provider": row["provider"],
        "report": row["report"], "error_code": row["error_code"],
        "error_message": row["error_message"], "attempts": row["attempts"],
        "cancel_requested": row["cancel_requested"],
        "created_at": _iso(row["created_at"]), "completed_at": _iso(row["completed_at"]),
    }


def revision_json(row, can_redo=None):
    data = {
        "id": row["id"], "number": row["revision_number"],
        "parent_id": row["parent_revision_id"], "source": row["source"],
        "message": row["message"], "created_at": _iso(row["created_at"]),
    }
    if "scene" in row:
        data["scene"] = row["scene"]
        data["can_undo"] = row["parent_revision_id"] is not None
    if "operation_count" in row:
        data["operation_count"] = row["operation_count"]
    if can_redo is not None:
        data["can_redo"] = can_redo
    return data


def _load_project(conn, public_id):
    project = store.get_project(conn, session["user"], public_id)
    if project is None:
        abort(404)
    return project


def _revision_payload(conn, revision):
    return revision_json(revision, can_redo=store.can_redo(conn, revision["id"]))


# ------------------------------------------------------------------ pages

@reality_bp.route("", strict_slashes=False)
def dashboard():
    if "user" not in session:
        return redirect(url_for("login"))
    return render_template("reality/dashboard.html", user=session["user"],
                           available=runtime.enabled(), space_types=catalog.SPACE_TYPES)


@reality_bp.route("/projects/<project_id>")
def workspace(project_id):
    if "user" not in session:
        return redirect(url_for("login"))
    if not runtime.enabled():
        return render_template("reality/dashboard.html", user=session["user"],
                               available=False, space_types=catalog.SPACE_TYPES), 503
    with get_db() as conn:
        project = _load_project(conn, project_id)
    return render_template("reality/workspace.html", user=session["user"], project=project_json(project))


# --------------------------------------------------------------- projects

@reality_bp.route("/api/status")
@api_login_required
def status():
    settings = runtime.settings()
    return jsonify({
        "success": True,
        "providers": available_providers(),
        "limits": {
            "max_image_mb": settings.max_image_mb, "max_video_mb": settings.max_video_mb,
            "max_video_seconds": settings.max_video_seconds,
            "min_video_seconds": settings.min_video_seconds,
            "min_images": settings.min_images_for_reconstruction,
            "max_images_per_upload": settings.max_images_per_upload,
        },
        "billing": {"charges_credits": False,
                    "note": "Reality usage is recorded but not charged; billing is pending owner approval."},
    })


@reality_bp.route("/api/catalog")
@api_login_required
def get_catalog():
    return jsonify({"success": True, **catalog.public_catalog()})


@reality_bp.route("/api/projects", methods=["GET"])
@api_login_required
def list_projects():
    include_archived = request.args.get("archived") == "1"
    with get_db() as conn:
        rows = store.list_projects(conn, session["user"], include_archived)
    return jsonify({"success": True, "projects": [project_json(r) for r in rows]})


@reality_bp.route("/api/projects", methods=["POST"])
@api_login_required
@limiter.limit("30 per hour", key_func=_user_key)
def create_project():
    data = _json_body()
    try:
        title = _clean_text(data.get("title"), TITLE_MAX, "Title", required=True)
        description = _clean_text(data.get("description"), DESCRIPTION_MAX, "Description")
    except ValueError as error:
        return _error(str(error), 422, "invalid_input")
    space_type = data.get("space_type") or "other"
    if space_type not in catalog.SPACE_TYPES:
        return _error("Unknown space type.", 422, "invalid_input")
    try:
        with get_db() as conn:
            project = store.create_project(conn, session["user"], title, description, space_type,
                                           runtime.settings().max_projects_per_user)
    except store.LimitExceeded as error:
        return _error(str(error), 429, "limit_exceeded")
    return jsonify({"success": True, "project": project_json(project)}), 201


@reality_bp.route("/api/projects/<project_id>", methods=["GET"])
@api_login_required
def get_project(project_id):
    with get_db() as conn:
        project = _load_project(conn, project_id)
        revision = store.current_revision(conn, project)
        payload = {
            "success": True,
            "project": project_json(project),
            "revision": _revision_payload(conn, revision),
            "assets": [asset_json(a, session["user"]) for a in store.list_assets(conn, project["id"])
                       if a["kind"] != "frame"],
            "jobs": [job_json(j) for j in store.list_jobs(conn, project["id"], limit=20)],
        }
    return jsonify(payload)


@reality_bp.route("/api/projects/<project_id>", methods=["PATCH"])
@api_login_required
def update_project(project_id):
    data = _json_body()
    try:
        title = _clean_text(data["title"], TITLE_MAX, "Title", required=True) if "title" in data else None
        description = (_clean_text(data["description"], DESCRIPTION_MAX, "Description")
                       if "description" in data else None)
    except ValueError as error:
        return _error(str(error), 422, "invalid_input")
    space_type = data.get("space_type")
    if space_type is not None and space_type not in catalog.SPACE_TYPES:
        return _error("Unknown space type.", 422, "invalid_input")
    with get_db() as conn:
        project = _load_project(conn, project_id)
        store.update_project(conn, project["id"], title=title, description=description,
                             space_type=space_type)
        project = store.get_project(conn, session["user"], project_id)
    return jsonify({"success": True, "project": project_json(project)})


@reality_bp.route("/api/projects/<project_id>/archive", methods=["POST"])
@api_login_required
def archive_project(project_id):
    with get_db() as conn:
        project = _load_project(conn, project_id)
        store.archive_project(conn, project["id"])
    return jsonify({"success": True})


# ----------------------------------------------------------------- uploads

def _scan(file_storage, max_bytes):
    """Malware scan using the existing ClamAV integration (fails closed)."""
    if not runtime.settings().require_malware_scan:
        logger.warning("Reality upload accepted WITHOUT malware scanning (REALITY_REQUIRE_MALWARE_SCAN=false)")
        return None
    from services.malware_scanner import MalwareDetected, MalwareScannerError, scan_upload
    try:
        scan_upload(file_storage, max_bytes=max_bytes)
    except MalwareDetected:
        return _error("The upload was rejected by malware scanning.", 400, "malware_detected")
    except MalwareScannerError:
        logger.exception("Reality upload scanner unavailable or failed")
        return _error("Secure upload scanning is unavailable. Configure ClamAV and try again.",
                      503, "scanner_unavailable")
    finally:
        file_storage.stream.seek(0)
    return None


@reality_bp.route("/api/projects/<project_id>/upload", methods=["POST"])
@api_login_required
@limiter.limit("60 per hour", key_func=_user_key)
def upload(project_id):
    settings, storage = runtime.settings(), runtime.storage()
    kind = request.args.get("kind", "image")
    if kind not in ("image", "video"):
        return _error("kind must be 'image' or 'video'.", 422, "invalid_input")
    per_file = (settings.max_image_mb if kind == "image" else settings.max_video_mb) * 1024 * 1024
    count = settings.max_images_per_upload if kind == "image" else 1
    # Route-level body limit (Flask 3.1); the global MAX_CONTENT_LENGTH is unchanged.
    request.max_content_length = per_file * count + 1024 * 1024

    with get_db() as conn:
        project = _load_project(conn, project_id)

    files = [f for f in request.files.getlist("files") if f and f.filename]
    if not files:
        return _error("Choose at least one file.", 422, "no_files")
    if len(files) > count:
        return _error(f"Upload at most {count} file(s) at a time.", 422, "too_many_files")

    accepted, rejected = [], []
    for file_storage in files:
        name = file_storage.filename[:200]
        blocked = _scan(file_storage, per_file)
        if blocked is not None:
            return blocked
        temp_path = None
        try:
            temp_path, size, digest = storage.receive(file_storage.stream, per_file)
            asset_public_id = new_public_id("ast")
            if kind == "image":
                info = media.inspect_image(temp_path)
                key = storage.build_key(project["public_id"], "source_image", asset_public_id, info.extension)
                storage.adopt(temp_path, key)
                temp_path = None
                record = dict(kind="source_image", mime_type=info.mime_type, width=info.width,
                              height=info.height, metadata={"sharpness": info.sharpness,
                                                            "dhash": f"{info.dhash:016x}",
                                                            "warnings": info.warnings})
            else:
                info = media.probe_video(temp_path)
                if info.duration_seconds > settings.max_video_seconds:
                    raise media.MediaError(f"Videos can be at most {settings.max_video_seconds} seconds long.")
                if info.duration_seconds < settings.min_video_seconds:
                    raise media.MediaError(f"Videos must be at least {settings.min_video_seconds} seconds long.")
                key = storage.build_key(project["public_id"], "source_video", asset_public_id, info.extension)
                storage.adopt(temp_path, key)
                temp_path = None
                record = dict(kind="source_video", mime_type=info.mime_type, width=info.width,
                              height=info.height, duration_seconds=info.duration_seconds, metadata={})
            with get_db() as conn:
                row = store.add_asset(conn, project["id"], session["user"], storage_key=key,
                                      file_size=size, sha256=digest, original_name=name,
                                      public_id=asset_public_id, **record)
                store.touch_project(conn, project["id"])
            accepted.append(asset_json(row, session["user"]))
        except (media.MediaError, StorageError) as error:
            rejected.append({"file": name, "error": str(error)})
        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)

    status_code = 201 if accepted else 422
    return jsonify({"success": bool(accepted), "accepted": accepted, "rejected": rejected}), status_code


@reality_bp.route("/api/projects/<project_id>/assets")
@api_login_required
def list_assets(project_id):
    with get_db() as conn:
        project = _load_project(conn, project_id)
        rows = store.list_assets(conn, project["id"])
    include_frames = request.args.get("frames") == "1"
    return jsonify({"success": True, "assets": [asset_json(r, session["user"]) for r in rows
                                                if include_frames or r["kind"] != "frame"]})


@reality_bp.route("/api/assets/<asset_id>/download")
@api_login_required
def download_asset(asset_id):
    with get_db() as conn:
        asset = store.get_asset(conn, session["user"], asset_id)
    if asset is None:
        abort(404)
    return _send_asset(asset)


def _send_asset(asset):
    try:
        path = runtime.storage().path_for(asset["storage_key"])
    except StorageError:
        abort(404)
    if not path.is_file():
        abort(404)
    response = send_file(path, mimetype=asset["mime_type"],
                         as_attachment=asset["kind"] == "export",
                         download_name=asset["original_name"] or path.name,
                         conditional=True, max_age=0)
    response.headers["Cache-Control"] = "private, no-store"
    return response


# -------------------------------------------------------------------- jobs

@reality_bp.route("/api/projects/<project_id>/reconstruct", methods=["POST"])
@api_login_required
@limiter.limit("20 per hour", key_func=_user_key)
def reconstruct(project_id):
    settings = runtime.settings()
    data = _json_body()
    mode = data.get("mode")
    if mode not in ("image", "video"):
        return _error("mode must be 'image' or 'video'.", 422, "invalid_input")
    with get_db() as conn:
        project = _load_project(conn, project_id)
        if project["status"] == "archived":
            return _error("This project is archived.", 409, "archived")
        kind = "source_image" if mode == "image" else "source_video"
        sources = store.list_assets(conn, project["id"], kinds=[kind])
        requested = data.get("asset_ids")
        if requested is not None:
            if not isinstance(requested, list):
                return _error("asset_ids must be a list.", 422, "invalid_input")
            wanted = set(requested)
            sources = [s for s in sources if s["public_id"] in wanted]
        if mode == "video":
            sources = sources[-1:]
        if not sources:
            return _error(f"Upload {'photos' if mode == 'image' else 'a video'} first.", 422, "no_sources")
        if mode == "image" and len(sources) < settings.min_images_for_reconstruction:
            return _error(
                f"{len(sources)} photos uploaded; at least {settings.min_images_for_reconstruction} "
                "overlapping photos are needed for reconstruction.",
                422, "insufficient_capture",
            )
        try:
            job = store.create_job(conn, project["id"], session["user"],
                                   f"{mode}_reconstruction",
                                   {"asset_ids": [s["public_id"] for s in sources]},
                                   settings.max_active_jobs_per_user)
        except store.LimitExceeded as error:
            return _error(str(error), 429, "limit_exceeded")
    return jsonify({"success": True, "job": job_json(job)}), 202


@reality_bp.route("/api/projects/<project_id>/jobs")
@api_login_required
def project_jobs(project_id):
    with get_db() as conn:
        project = _load_project(conn, project_id)
        rows = store.list_jobs(conn, project["id"])
    return jsonify({"success": True, "jobs": [job_json(r) for r in rows]})


@reality_bp.route("/api/jobs/<job_id>")
@api_login_required
def get_job(job_id):
    with get_db() as conn:
        job = store.get_job(conn, session["user"], job_id)
    if job is None:
        abort(404)
    return jsonify({"success": True, "job": job_json(job)})


@reality_bp.route("/api/jobs/<job_id>/cancel", methods=["POST"])
@api_login_required
def cancel_job(job_id):
    with get_db() as conn:
        job = store.get_job(conn, session["user"], job_id)
        if job is None:
            abort(404)
        if not store.request_cancel(conn, job["id"]):
            return _error("This job has already finished.", 409, "not_cancellable")
        job = store.get_job(conn, session["user"], job_id)
    return jsonify({"success": True, "job": job_json(job)})


# ---------------------------------------------------------- scene/revisions

def _scene_context(conn, project):
    return {"object_asset_ids": store.object_asset_ids(conn, project["id"])}


def _commit(owner, project_id, data, source, allowed=None):
    operations = data.get("operations")
    base = data.get("base_revision_id")
    if not isinstance(base, int):
        return _error("base_revision_id is required.", 422, "invalid_input")
    message = data.get("message") if isinstance(data.get("message"), str) else ""
    try:
        with get_db() as conn:
            project = store.get_project(conn, owner, project_id)
            if project is None:
                abort(404)
            revision, results = store.commit_revision(
                conn, owner, project_id, base, operations, source, message,
                context=_scene_context(conn, project), allowed=allowed,
            )
            payload = _revision_payload(conn, revision)
    except scene_ops.SceneValidationError as error:
        return _error(str(error), 422, "invalid_operation")
    except store.RevisionConflict as conflict:
        return _error(str(conflict), 409, "revision_conflict",
                      current_revision_id=conflict.current_revision_id)
    return jsonify({"success": True, "revision": payload, "results": results}), 201


@reality_bp.route("/api/projects/<project_id>/scene")
@api_login_required
def get_scene(project_id):
    with get_db() as conn:
        project = _load_project(conn, project_id)
        revision = store.current_revision(conn, project)
        payload = _revision_payload(conn, revision)
    return jsonify({"success": True, "revision": payload})


@reality_bp.route("/api/projects/<project_id>/revisions", methods=["GET"])
@api_login_required
def list_revisions(project_id):
    with get_db() as conn:
        project = _load_project(conn, project_id)
        rows = store.list_revisions(conn, project["id"])
    return jsonify({"success": True, "current_revision_id": project["current_revision_id"],
                    "revisions": [revision_json(r) for r in rows]})


@reality_bp.route("/api/projects/<project_id>/revisions", methods=["POST"])
@api_login_required
@limiter.limit("600 per hour", key_func=_user_key)
def create_revision(project_id):
    data = _json_body()
    source = "ai" if data.get("source") == "ai" else "user"
    allowed = scene_ops.AI_ALLOWED_OPS if source == "ai" else None
    return _commit(session["user"], project_id, data, source, allowed)


@reality_bp.route("/api/projects/<project_id>/undo", methods=["POST"], defaults={"direction": "undo"})
@reality_bp.route("/api/projects/<project_id>/redo", methods=["POST"], defaults={"direction": "redo"})
@api_login_required
def undo_redo(project_id, direction):
    base = _json_body().get("base_revision_id")
    try:
        with get_db() as conn:
            result = store.move_pointer(conn, session["user"], project_id, direction,
                                        base if isinstance(base, int) else None)
            if result is None:
                abort(404)
            revision, moved = result
            payload = _revision_payload(conn, revision)
    except store.RevisionConflict as conflict:
        return _error(str(conflict), 409, "revision_conflict",
                      current_revision_id=conflict.current_revision_id)
    return jsonify({"success": True, "moved": moved, "revision": payload})


@reality_bp.route("/api/projects/<project_id>/redesign", methods=["POST"])
@api_login_required
@limiter.limit("30 per hour", key_func=_user_key)
def redesign_proposal(project_id):
    data = _json_body()
    with get_db() as conn:
        project = _load_project(conn, project_id)
        revision = store.current_revision(conn, project)
        context = _scene_context(conn, project)
    try:
        from ai.inference import ask_ai
        proposal = redesign.propose(
            data.get("prompt"), revision["scene"], context,
            ask=lambda messages: ask_ai(messages, temperature=0.2, max_tokens=1800),
        )
    except redesign.RedesignError as error:
        return _error(str(error), error.status, "redesign_failed")
    return jsonify({"success": True, "base_revision_id": revision["id"], **proposal})


@reality_bp.route("/api/projects/<project_id>/export", methods=["POST"])
@api_login_required
@limiter.limit("20 per hour", key_func=_user_key)
def export_project(project_id):
    with get_db() as conn:
        project = _load_project(conn, project_id)
        revision = store.current_revision(conn, project)
        asset = exporter.build_export(conn, runtime.storage(), project, revision)
    return jsonify({"success": True, "export": asset_json(asset, session["user"])}), 201


@reality_bp.route("/api/projects/<project_id>/client-token", methods=["POST"])
@api_login_required
@limiter.limit("60 per hour", key_func=_user_key)
def client_token(project_id):
    with get_db() as conn:
        project = _load_project(conn, project_id)
    token = tokens.issue_client_token(current_app.secret_key, session["user"], project["public_id"])
    api_base = request.host_url.rstrip("/") + "/reality/api/client"
    return jsonify({
        "success": True,
        "token": token,
        "expires_in": runtime.settings().client_token_ttl_seconds,
        "api_base": api_base,
        "project_id": project["public_id"],
    })


@reality_bp.route("/api/projects/<project_id>/pair", methods=["POST"])
@api_login_required
@limiter.limit("10 per minute;30 per hour", key_func=_user_key)
def pair_headset(project_id):
    """Confirm a headset's pairing code for this project (code shown in the headset)."""
    with get_db() as conn:
        project = _load_project(conn, project_id)
        if project["status"] == "archived":
            return _error("This project is archived.", 409, "archived")
        try:
            result = pairing.claim(conn, _json_body().get("code"), session["user"], project)
        except pairing.PairingError as error:
            return _error(str(error), error.status, error.code)
    return jsonify({"success": True, "device_label": result["device_label"]})


# ===================================================== Unity client (Bearer)

def _client_auth(scope):
    if not runtime.enabled():
        return None, _error("Lionex Reality is temporarily unavailable.", 503, "reality_unavailable")
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None, _error("Missing bearer token.", 401, "token_required")
    try:
        claims = tokens.verify_client_token(current_app.secret_key, header[7:].strip(),
                                            runtime.settings().client_token_ttl_seconds)
    except tokens.TokenError as error:
        return None, _error(str(error), 401, "token_invalid")
    if scope not in claims["s"]:
        return None, _error("Token does not allow this action.", 403, "insufficient_scope")
    return claims, None


def _client_key():
    header = request.headers.get("Authorization", "")
    return "reality-client:" + (header[-24:] if header else get_remote_address())


@reality_client_bp.route("/api/client/project")
@limiter.limit("600 per hour", key_func=_client_key)
def client_project():
    claims, failure = _client_auth("scene:read")
    if failure:
        return failure
    with get_db() as conn:
        project = store.get_project(conn, claims["u"], claims["p"])
        if project is None:
            return _error("Project not found.", 404, "not_found")
        revision = store.current_revision(conn, project)
        assets = store.list_assets(conn, project["id"], kinds=["mesh", "gaussian_splat", "object_model"])
        payload = {
            "success": True,
            "project": project_json(project),
            "revision": _revision_payload(conn, revision),
            "assets": [asset_json(a, claims["u"]) for a in assets],
            "catalog": catalog.public_catalog(),
        }
    return jsonify(payload)


@reality_client_bp.route("/api/client/revisions", methods=["POST"])
@limiter.limit("600 per hour", key_func=_client_key)
def client_revision():
    claims, failure = _client_auth("scene:write")
    if failure:
        return failure
    return _commit(claims["u"], claims["p"], _json_body(), "unity")


@reality_client_bp.route("/api/client/pair/start", methods=["POST"])
@limiter.limit("10 per hour")
def client_pair_start():
    """Headset asks for a short code to show the user. No authentication by design."""
    if not runtime.enabled():
        return _error("Lionex Reality is temporarily unavailable.", 503, "reality_unavailable")
    label = _json_body().get("device_label")
    label = label.strip()[:60] if isinstance(label, str) else ""
    try:
        with get_db() as conn:
            result = pairing.start(conn, label)
    except pairing.PairingError as error:
        return _error(str(error), error.status, error.code)
    return jsonify({"success": True, "poll_interval": 3, **result}), 201


@reality_client_bp.route("/api/client/pair/poll", methods=["POST"])
@limiter.limit("60 per minute")
def client_pair_poll():
    """Headset polls with its device secret; receives a client token once the code is confirmed."""
    if not runtime.enabled():
        return _error("Lionex Reality is temporarily unavailable.", 503, "reality_unavailable")
    try:
        with get_db() as conn:
            result = pairing.poll(conn, _json_body().get("device_secret"))
    except pairing.PairingError as error:
        return _error(str(error), error.status, error.code)
    if result is None:
        return jsonify({"success": True, "status": "pending"}), 202
    owner, project_public_id = result
    token = tokens.issue_client_token(current_app.secret_key, owner, project_public_id)
    return jsonify({
        "success": True, "status": "paired", "token": token, "project_id": project_public_id,
        "api_base": request.host_url.rstrip("/") + "/reality/api/client",
        "expires_in": runtime.settings().client_token_ttl_seconds,
    })


@reality_client_bp.route("/files/<token>")
@limiter.limit("1200 per hour")
def signed_file(token):
    if not runtime.enabled():
        abort(503)
    try:
        claims = tokens.verify_download_token(current_app.secret_key, token,
                                              runtime.settings().download_url_ttl_seconds)
    except tokens.TokenError:
        abort(404)
    with get_db() as conn:
        asset = store.get_asset(conn, claims["u"], claims["a"])
    if asset is None:
        abort(404)
    return _send_asset(asset)


@reality_bp.errorhandler(404)
@reality_client_bp.errorhandler(404)
def _not_found(error_obj):
    if request.path.startswith("/reality/api/"):
        return _error("Not found.", 404, "not_found")
    return error_obj.get_response()
