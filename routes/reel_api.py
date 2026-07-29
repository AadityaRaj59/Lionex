from flask import Blueprint, request, jsonify, current_app, session
from services.reel_service import ReelService

reels_bp = Blueprint("reels", __name__)


def reel_service():
    return ReelService(current_app.config["DATABASE"])


# GET REELS FEED

@reels_bp.route("/api/reels", methods=["GET"])
def get_reels():

    limit = request.args.get("limit", 20, type=int)
    offset = request.args.get("offset", 0, type=int)

    reels = reel_service().get_reels(limit, offset)

    return jsonify({
        "success": True,
        "count": len(reels),
        "reels": reels
    })


# GET SINGLE REEL

@reels_bp.route("/api/reels/<int:reel_id>", methods=["GET"])
def get_reel(reel_id):

    user_id = request.args.get("user_id", type=int)

    if user_id:
        reel = reel_service().get_reel_state(reel_id, user_id)
    else:
        reel = reel_service().get_reel(reel_id)

    if not reel:
        return jsonify({
            "success": False,
            "message": "Reel not found."
        }), 404

    return jsonify({
        "success": True,
        "reel": reel
    })


# ADD VIEW

@reels_bp.route("/api/reels/view", methods=["POST"])
def add_view():

    data = request.get_json() or {}

    reel_id = data.get("reel_id")
    service = reel_service()

    user_id = service.get_user_id(session["user"])

    service.add_view(
        data["reel_id"],
        user_id
     )

    reel_service().add_view(reel_id, user_id)

    return jsonify({
        "success": True
    })



# UPDATE WATCH TIME

@reels_bp.route("/api/reels/watch", methods=["POST"])
def update_watch_time():

    data = request.get_json() or {}

    service = reel_service()

    user_id = service.get_user_id(session["user"])

    service.update_watch_time(
        data["reel_id"],
        user_id,
        data.get("seconds", 0),
        data.get("completed", False)
    )

    return jsonify({
        "success": True
    })

# LIKE REEL

@reels_bp.route("/api/reels/like", methods=["POST"])
def like_reel():

    data = request.get_json() or {}

    service = reel_service()

    user_id = service.get_user_id(session["user"])

    result = service.like_reel(
        data["reel_id"],
        user_id
    )

    return jsonify(result)

# UNLIKE REEL

@reels_bp.route("/api/reels/unlike", methods=["POST"])
def unlike_reel():

    data = request.get_json() or {}

    service = reel_service()

    user_id = service.get_user_id(session["user"])

    result = service.unlike_reel(
        data["reel_id"],
        user_id
    )

    return jsonify(result)

# SAVE REEL

@reels_bp.route("/api/reels/save", methods=["POST"])
def save_reel():

    data = request.get_json() or {}

    service = reel_service()

    user_id = service.get_user_id(session["user"])

    result = service.save_reel(
        data["reel_id"],
        user_id
    )

    return jsonify(result)

# =====================================================
# UNSAVE REEL
# =====================================================

@reels_bp.route("/api/reels/unsave", methods=["POST"])
def unsave_reel():

    data = request.get_json() or {}

    service = reel_service()

    user_id = service.get_user_id(session["user"])

    result = service.unsave_reel(
        data["reel_id"],
        user_id
    )

    return jsonify(result)


# =====================================================
# REPOST REEL
# =====================================================

@reels_bp.route("/api/reels/repost", methods=["POST"])
def repost_reel():

    data = request.get_json() or {}

    service = reel_service()

    user_id = service.get_user_id(session["user"])

    result = service.repost_reel(
        data["reel_id"],
        user_id
    )

    return jsonify(result)

# =====================================================
# UNDO REPOST
# =====================================================

@reels_bp.route("/api/reels/undo-repost", methods=["POST"])
def undo_repost():

    data = request.get_json() or {}

    service = reel_service()

    user_id = service.get_user_id(session["user"])

    result = service.undo_repost(
        data["reel_id"],
        user_id
    )

    return jsonify(result)


# Comments

@reels_bp.route("/api/reels/comment", methods=["POST"])
def add_comment():

    data = request.get_json() or {}

    service = reel_service()

    user_id = service.get_user_id(session["user"])

    result = service.add_comment(
        data["reel_id"],
        user_id,
        data["comment"],
        data.get("parent_comment")
    )

    return jsonify(result)


@reels_bp.route("/api/reels/comment/<int:comment_id>", methods=["PUT"])
def edit_comment(comment_id):

    data = request.get_json() or {}

    service = reel_service()

    user_id = service.get_user_id(session["user"])

    result = service.edit_comment(
        comment_id,
        user_id,
        data["comment"]
    )

    return jsonify(result)
    
    
@reels_bp.route("/api/reels/comment/<int:comment_id>", methods=["DELETE"])
def delete_comment(comment_id):

    data = request.get_json() or {}

    service = reel_service()

    user_id = service.get_user_id(session["user"])

    result = service.delete_comment(
        comment_id,
        user_id
    )

    return jsonify(result)


def share_reel():

    data = request.get_json() or {}

    service = reel_service()

    user_id = service.get_user_id(session["user"])

    result = service.share_reel(
        data["reel_id"],
        user_id,
        data.get("shared_to", "external")
    )

    return jsonify(result)
    

# Replies

@reels_bp.route("/api/reels/replies/<int:comment_id>", methods=["GET"])
def get_replies(comment_id):

    replies = reel_service().get_replies(comment_id)

    return jsonify({
        "success": True,
        "replies": replies
    })
    
# Shares

@reels_bp.route("/api/reels/share", methods=["POST"])

@reels_bp.route("/api/reels/copy-link", methods=["POST"])
def copy_link():

    data = request.get_json() or {}

    service = reel_service()

    user_id = service.get_user_id(session["user"])

    result = service.copy_link(
        data["reel_id"],
        user_id
    )

    return jsonify(result)


@reels_bp.route("/api/reels/shares/<int:reel_id>", methods=["GET"])
def get_shares(reel_id):

    shares = reel_service().get_shares(reel_id)

    return jsonify({
        "success": True,
        "shares": shares
    })


# Reports

@reels_bp.route("/api/reels/report", methods=["POST"])
def report_reel():

    data = request.get_json() or {}

    service = reel_service()

    user_id = service.get_user_id(session["user"])

    result = service.report_reel(
        data["reel_id"],
        user_id,
        data["reason"]
    )

    return jsonify(result)


# Not Interested

@reels_bp.route("/api/reels/not-interested", methods=["POST"])
def mark_not_interested():

    data = request.get_json() or {}

    service = reel_service()

    user_id = service.get_user_id(session["user"])

    result = service.mark_not_interested(
        data["reel_id"],
        user_id
    )

    return jsonify(result)

# Reel State

@reels_bp.route("/api/reels/state/<int:reel_id>", methods=["GET"])
def get_reel_state(reel_id):

    service = reel_service()

    user_id = service.get_user_id(session["user"])

    reel = service.get_reel_state(
        reel_id,
        user_id
    )

    if not reel:
        return jsonify({
            "success": False,
            "message": "Reel not found."
        }), 404

    return jsonify({
        "success": True,
        "reel": reel
    })
    
@reels_bp.route("/api/reels/state/<int:reel_id>", methods=["GET"])
def get_reel_state(reel_id):

    service = reel_service()

    user_id = service.get_user_id(session["user"])

    reel = service.get_reel_state(
        reel_id,
        user_id
    )

    if not reel:
        return jsonify({
            "success": False,
            "message": "Reel not found."
        }), 404

    return jsonify({
        "success": True,
        "reel": reel
    })
