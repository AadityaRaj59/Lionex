from flask import (
    Blueprint,
    request,
    session,
    jsonify
)

from services.studio_service import (
    create_generation_job,
    get_generation_job
)


# =====================================================
# BLUEPRINT
# =====================================================

studio_bp = Blueprint(
    "studio",
    __name__,
    url_prefix="/studio/api"
)


# =====================================================
# CREATE GENERATION
# =====================================================

@studio_bp.route(
    "/generate",
    methods=["POST"]
)
def generate():

    # ==========================================
    # LOGIN CHECK
    # ==========================================

    if "user" not in session:

        return jsonify({
            "success": False,
            "error": "Login required."
        }), 401

    # ==========================================
    # JSON CHECK
    # ==========================================

    data = request.get_json(
        silent=True
    )

    if not data:

        return jsonify({
            "success": False,
            "error": "JSON body required."
        }), 400

    # ==========================================
    # REQUEST DATA
    # ==========================================

    generation_type = data.get(
        "type",
        ""
    ).strip()

    prompt = data.get(
        "prompt",
        ""
    ).strip()

    model = data.get(
        "model"
    )

    negative_prompt = data.get(
        "negative_prompt"
    )

    # ==========================================
    # CREATE JOB
    # ==========================================

    try:

        job = create_generation_job(
            user=session["user"],
            generation_type=generation_type,
            prompt=prompt,
            model=model,
            negative_prompt=negative_prompt
        )

        return jsonify({

            "success": True,

            "message":
                "Generation job created.",

            "job": job

        }), 201

    except ValueError as e:

        return jsonify({
            "success": False,
            "error": str(e)
        }), 400

    except Exception as e:

        print(
            "STUDIO GENERATE ERROR:",
            e
        )

        return jsonify({
            "success": False,
            "error":
                "Unable to create generation job."
        }), 500


# =====================================================
# GET JOB STATUS
# =====================================================

@studio_bp.route(
    "/jobs/<int:job_id>",
    methods=["GET"]
)
def get_job(job_id):

    # ==========================================
    # LOGIN CHECK
    # ==========================================

    if "user" not in session:

        return jsonify({
            "success": False,
            "error": "Login required."
        }), 401

    # ==========================================
    # FETCH JOB
    # ==========================================

    try:

        job = get_generation_job(
            job_id=job_id,
            user=session["user"]
        )

        if not job:

            return jsonify({
                "success": False,
                "error": "Job not found."
            }), 404

        return jsonify({
            "success": True,
            "job": job
        })

    except Exception as e:

        print(
            "STUDIO JOB ERROR:",
            e
        )

        return jsonify({
            "success": False,
            "error":
                "Unable to retrieve generation job."
        }), 500
