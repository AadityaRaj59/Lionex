from flask import (
    Blueprint,
    request,
    session,
    jsonify
)

from utils.database import db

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

    # ==========================================
    # LOGIN CHECK
    # ==========================================

    if "user" not in session:
        return jsonify({
            "success": False,
            "message": "Login required."
        }), 401

    # ==========================================
    # FILE CHECK
    # ==========================================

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

    # ==========================================
    # FORM DATA
    # ==========================================

    username = session["user"]

    caption = request.form.get(
        "content",
        ""
    )

    video_type = request.form.get(
        "video_type",
        "feed"
    )

    # ==========================================
    # PROCESS
    # ==========================================

    try:

        result = process_video(
            file=file,
            username=username,
            video_type=video_type
        )

        conn = db()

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

                ?,?,?,?,?,?,?,?,?,?,?,?,?,?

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

        conn.commit()

        conn.close()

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
