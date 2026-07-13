from flask import (
    Blueprint,
    request,
    session,
    jsonify
)

from services.video_service import (
    allowed_video,
    process_video
)

video_bp = Blueprint(
    "video",
    __name__
)


@video_bp.route("/upload-video", methods=["POST"])
def upload_video():

    if "user" not in session:
        return jsonify({
            "success": False,
            "message": "Login required."
        }), 401

    if "video" not in request.files:
        return jsonify({
            "success": False,
            "message": "No video uploaded."
        }), 400

    file = request.files["video"]

    if file.filename == "":
        return jsonify({
            "success": False,
            "message": "No file selected."
        }), 400

    if not allowed_video(file.filename):
        return jsonify({
            "success": False,
            "message": "Unsupported video format."
        }), 400

    video_type = request.form.get(
        "video_type",
        "feed"
    )

    try:

        result = process_video(
            file=file,
            username=session["user"],
            video_type=video_type
        )

        return jsonify({
            "success": True,
            "message": "Video uploaded successfully.",
            "video": result
        })

    except Exception as e:

        return jsonify({
            "success": False,
            "message": str(e)
        }), 500
