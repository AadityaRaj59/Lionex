from flask import (
    Blueprint,
    request,
    session,
    jsonify
)

from utils.database import db

from services.malware_scanner import (
    scan_upload,
    MalwareDetected,
    MalwareScannerError,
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


    username = session["user"]

    caption = request.form.get(
        "content",
        ""
    )

    # This endpoint handles user-uploaded videos; store every one as a Reel.
    # Keep this server-side so older clients sending "feed" cannot bypass it.
    video_type = "reel"


    # Scan the original upload before video processing or public storage.
    try:
        scan_upload(file)
    except MalwareDetected:
        app_logger = __import__("logging").getLogger(__name__)
        app_logger.warning(
            "Malware upload blocked for authenticated user %s",
            username,
        )
        return jsonify({
            "success": False,
            "error": "malware_detected",
            "message": "Upload blocked: malware detected.",
        }), 422
    except MalwareScannerError:
        __import__("logging").getLogger(__name__).exception(
            "Malware scanner failed for authenticated user %s",
            username,
        )
        return jsonify({
            "success": False,
            "error": "scanner_unavailable",
            "message": "Upload blocked because security scanning is unavailable.",
        }), 503

    try:

        result = process_video(
            file=file,
            username=username,
            video_type=video_type
        )

        conn = db()


        user = conn.execute("""

            SELECT id
            FROM users
            WHERE username = %s

        """, (username,)).fetchone()

        if not user:

            conn.close()

            return jsonify({

                "success": False,
                "message": "User not found."

            }), 404

        user_id = user["id"]


        if video_type == "feed":

            conn.execute("""

                INSERT INTO posts(

                    author,
                    username,
                    content,

                    media_type,

                    video,
                    thumbnail,

                    duration,
                    width,
                    height,

                    file_size,

                    aspect_ratio,

                    codec,
                    fps,

                    type

                )

                VALUES(

                    %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s

                )

            """, (

                username,
                username,
                caption,

                "video",

                result["video"],
                result["thumbnail"],

                result["duration"],
                result["width"],
                result["height"],

                result["file_size"],

                result["aspect_ratio"],

                result["codec"],
                result["fps"],

                "user"

            ))



        elif video_type == "reel":

            conn.execute("""

                INSERT INTO reels(

                    user_id,

                    video_url,
                    thumbnail_url,

                    caption,

                    duration

                )

                VALUES(

                    %s,%s,%s,%s,%s

                )

            """, (

                user_id,

                result["video"],
                result["thumbnail"],

                caption,

                result["duration"]

            ))

        conn.commit()

        conn.close()

        # Queue local AI video analysis after the Reel database write commits.
        try:
            from flask import current_app
            from pathlib import Path
            from services.ai_media_detector import enqueue_media_analysis
            media_path = Path(current_app.config["UPLOAD_FOLDER"]) / username / "videos" / "compressed" / result["filename"]
            enqueue_media_analysis(
                username=username,
                media_type="video",
                media_path=media_path,
                media_url=result["video"],
            )
        except Exception:
            __import__("logging").getLogger(__name__).exception("Unable to queue local AI video analysis")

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
