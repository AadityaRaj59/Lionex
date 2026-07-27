from flask import (
    Blueprint,
    request,
    session,
    jsonify,
    render_template,
    redirect,
    url_for
)

from services.payment_service import (
    create_payment_order,
    submit_payment_for_verification,
    get_or_create_wallet
)

from services.studio_service import (
    create_generation_job,
    get_generation_job,
    get_user_generation_jobs
)


# =====================================================
# BLUEPRINT
# =====================================================

studio_bp = Blueprint(
    "studio",
    __name__,
    url_prefix="/studio"
)


# =====================================================
# AUTH HELPER
# =====================================================

def _require_login_page():

    if "user" not in session:

        return redirect(
            url_for("login")
        )

    return None


# =====================================================
# GET USER GENERATION HISTORY
#
# URL:
# /studio/api/history
# =====================================================

@studio_bp.route(
    "/api/history",
    methods=["GET"]
)
def generation_history():

    if "user" not in session:

        return jsonify({
            "success": False,
            "error": "Login required."
        }), 401

    try:

        generation_type = request.args.get("type")

        jobs = get_user_generation_jobs(
            user=session["user"],
            generation_type=generation_type
        )

        return jsonify({
            "success": True,
            "jobs": jobs
        })

    except Exception as error:

        print(
            "STUDIO HISTORY ERROR:",
            error
        )

        return jsonify({
            "success": False,
            "error": "Unable to fetch generation history."
        }), 500
        
# =====================================================
# CREDIT WALLET HELPER
# =====================================================

def _get_credit_balance():

    if "user" not in session:
        return 0

    try:

        wallet = get_or_create_wallet(
            session["user"]
        )

        return int(
            wallet.get(
                "balance",
                0
            )
            or 0
        )

    except Exception as error:

        print(
            "MYSTUDIO WALLET ERROR:",
            error
        )

        return 0

# =====================================================
# MYSTUDIO — HOME
# =====================================================

@studio_bp.route("")
@studio_bp.route("/")
def home():

    auth_response = _require_login_page()

    if auth_response:
        return auth_response

    return render_template(
        "my_ai_studio.html",
        user=session["user"],
        credit_balance=_get_credit_balance()
    )

# =====================================================
# MYSTUDIO — VIDEO GENERATION PAGE
# =====================================================

@studio_bp.route("/videos")
def videos():

    auth_response = _require_login_page()

    if auth_response:
        return auth_response

    return render_template(
        "studio/videos.html",
        user=session["user"],
        credit_balance=_get_credit_balance()
    )

# =====================================================
# MYSTUDIO — IMAGE GENERATION PAGE
# =====================================================

@studio_bp.route("/images")
def images():

    auth_response = _require_login_page()

    if auth_response:
        return auth_response

    return render_template(
        "studio/images.html",
        user=session["user"],
        credit_balance=_get_credit_balance()
    )


# =====================================================
# MYSTUDIO — CREDITS PAGE
# =====================================================

@studio_bp.route("/credits")
def credits():

    auth_response = _require_login_page()

    if auth_response:
        return auth_response

    return render_template(
        "studio/credits.html",
        user=session["user"],
        credit_balance=_get_credit_balance()
    )
    
# =====================================================
# CREATE GENERATION JOB
#
# URL:
# /studio/api/generate
# =====================================================

@studio_bp.route(
    "/api/generate",
    methods=["POST"]
)
def generate():

    if "user" not in session:

        return jsonify({
            "success": False,
            "error": "Login required."
        }), 401

    data = request.get_json(
        silent=True
    )

    if not data:

        return jsonify({
            "success": False,
            "error": "JSON body required."
        }), 400

    generation_type = str(
        data.get("type") or ""
    ).strip()

    prompt = str(
        data.get("prompt") or ""
    ).strip()

    model = data.get(
        "model"
    )

    negative_prompt = data.get(
        "negative_prompt"
    )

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

            "job":
                job

        }), 201

    except ValueError as error:

        return jsonify({

            "success": False,

            "error":
                str(error)

        }), 400

    except Exception as error:

        print(
            "STUDIO GENERATE ERROR:",
            error
        )

        return jsonify({

            "success": False,

            "error":
                "Unable to create generation job."

        }), 500


# =====================================================
# GET GENERATION JOB
#
# URL:
# /studio/api/jobs/<job_id>
# =====================================================

@studio_bp.route(
    "/api/jobs/<int:job_id>",
    methods=["GET"]
)
def get_job(
    job_id
):

    if "user" not in session:

        return jsonify({

            "success": False,

            "error":
                "Login required."

        }), 401

    try:

        job = get_generation_job(
            job_id=job_id,
            user=session["user"]
        )

        if not job:

            return jsonify({

                "success": False,

                "error":
                    "Job not found."

            }), 404

        return jsonify({

            "success": True,

            "job":
                job

        })

    except Exception as error:

        print(
            "STUDIO JOB ERROR:",
            error
        )

        return jsonify({

            "success": False,

            "error":
                "Unable to retrieve generation job."

        }), 500


# =====================================================
# CREATE PAYMENT ORDER
#
# URL:
# /studio/api/payments/orders
# =====================================================

@studio_bp.route(
    "/api/payments/orders",
    methods=["POST"]
)
def create_payment():

    if "user" not in session:

        return jsonify({

            "success": False,

            "error":
                "Unauthorized."

        }), 401

    data = request.get_json(
        silent=True
    ) or {}

    package_code = str(
        data.get("package_code")
        or ""
    ).strip().lower()

    if not package_code:

        return jsonify({

            "success": False,

            "error":
                "Package is required."

        }), 400

    try:

        order = create_payment_order(
            user=session["user"],
            package_code=package_code
        )

        return jsonify({

            "success": True,

            "order": {

                "order_code":
                    order["order_code"],

                "package_code":
                    order["package_code"],

                "package_name":
                    order["package_name"],

                "amount_paise":
                    order["amount_paise"],

                "amount_rupees":
                    order["amount_rupees"],

                "credits":
                    order["credits"],

                "status":
                    order["status"]

            }

        }), 201

    except ValueError as error:

        return jsonify({

            "success": False,

            "error":
                str(error)

        }), 400

    except Exception as error:

        print(
            "MYSTUDIO PAYMENT ORDER ERROR:",
            error
        )

        return jsonify({

            "success": False,

            "error":
                "Unable to create payment order."

        }), 500


# =====================================================
# SUBMIT PAYMENT FOR VERIFICATION
#
# URL:
# /studio/api/payments/<order_code>/submit
# =====================================================

@studio_bp.route(
    "/api/payments/<order_code>/submit",
    methods=["POST"]
)
def submit_payment(
    order_code
):

    if "user" not in session:

        return jsonify({

            "success": False,

            "error":
                "Unauthorized."

        }), 401

    data = request.get_json(
        silent=True
    ) or {}

    utr = str(
        data.get("utr")
        or ""
    ).strip()

    if not utr:

        return jsonify({

            "success": False,

            "error":
                "Transaction reference is required."

        }), 400

    try:

        order = submit_payment_for_verification(
            user=session["user"],
            order_code=order_code,
            utr=utr
        )

        return jsonify({

            "success": True,

            "order": {

                "order_code":
                    order["order_code"],

                "package_code":
                    order["package_code"],

                "amount_paise":
                    order["amount_paise"],

                "amount_rupees":
                    order["amount_rupees"],

                "credits":
                    order["credits"],

                "utr":
                    order["utr"],

                "status":
                    order["status"]

            }

        }), 200

    except ValueError as error:

        return jsonify({

            "success": False,

            "error":
                str(error)

        }), 400

    except Exception as error:

        print(
            "MYSTUDIO PAYMENT SUBMISSION ERROR:",
            error
        )

        return jsonify({

            "success": False,

            "error":
                "Unable to submit payment for verification."

        }), 500
