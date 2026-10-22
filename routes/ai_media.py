"""Read-only status endpoint for local AI media analysis results."""
import json
from pathlib import Path
from urllib.parse import urlsplit

from flask import Blueprint, jsonify, request, session

from services.ai_media_detector import get_analysis_by_media_url

ai_media_bp = Blueprint("ai_media", __name__)


@ai_media_bp.get("/api/ai-media/status")
def ai_media_status():
    if "user" not in session:
        return jsonify({"ok": False, "error": "login_required"}), 401

    media_url = (request.args.get("media_url") or "").strip()
    parsed = urlsplit(media_url)
    if (
        parsed.scheme
        or parsed.netloc
        or not parsed.path.startswith("/static/uploads/")
        or ".." in Path(parsed.path).parts
    ):
        return jsonify({"ok": False, "error": "invalid_media_url"}), 400

    result = get_analysis_by_media_url(parsed.path)
    if result is None:
        return jsonify({"ok": True, "status": "not_checked"})

    return jsonify({
        "ok": True,
        "status": result["status"],
        "label": result["label"],
        "confidence": result["confidence"],
        "result": result["result"],
    })
