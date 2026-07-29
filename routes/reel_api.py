from flask import Blueprint, request, jsonify, current_app
from services.reel_service import ReelService

reels_bp = Blueprint("reels", __name__)


def reel_service():
    return ReelService(current_app.config["DATABASE"])


# =====================================================
# GET REELS FEED
# =====================================================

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


# =====================================================
# GET SINGLE REEL
# =====================================================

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


# =====================================================
# ADD VIEW
# =====================================================

@reels_bp.route("/api/reels/view", methods=["POST"])
def add_view():

    data = request.get_json() or {}

    reel_id = data.get("reel_id")
    user_id = data.get("user_id")

    reel_service().add_view(reel_id, user_id)

    return jsonify({
        "success": True
    })


# =====================================================
# UPDATE WATCH TIME
# =====================================================

@reels_bp.route("/api/reels/watch", methods=["POST"])
def update_watch_time():

    data = request.get_json() or {}

    reel_id = data.get("reel_id")
    user_id = data.get("user_id")
    seconds = data.get("seconds", 0)
    completed = data.get("completed", False)

    reel_service().update_watch_time(
        reel_id,
        user_id,
        seconds,
        completed
    )

    return jsonify({
        "success": True
    })
    
# =====================================================
# LIKE REEL
# =====================================================

@reels_bp.route("/api/reels/like", methods=["POST"])
def like_reel():

    data = request.get_json() or {}

    result = reel_service().like_reel(
        data["reel_id"],
        data["user_id"]
    )

    return jsonify(result)


# =====================================================
# UNLIKE REEL
# =====================================================

@reels_bp.route("/api/reels/unlike", methods=["POST"])
def unlike_reel():

    data = request.get_json() or {}

    result = reel_service().unlike_reel(
        data["reel_id"],
        data["user_id"]
    )

    return jsonify(result)


# =====================================================
# SAVE REEL
# =====================================================

@reels_bp.route("/api/reels/save", methods=["POST"])
def save_reel():

    data = request.get_json() or {}

    result = reel_service().save_reel(
        data["reel_id"],
        data["user_id"]
    )

    return jsonify(result)


# =====================================================
# UNSAVE REEL
# =====================================================

@reels_bp.route("/api/reels/unsave", methods=["POST"])
def unsave_reel():

    data = request.get_json() or {}

    result = reel_service().unsave_reel(
        data["reel_id"],
        data["user_id"]
    )

    return jsonify(result)


# =====================================================
# REPOST REEL
# =====================================================

@reels_bp.route("/api/reels/repost", methods=["POST"])
def repost_reel():

    data = request.get_json() or {}

    result = reel_service().repost_reel(
        data["reel_id"],
        data["user_id"]
    )

    return jsonify(result)


# =====================================================
# UNDO REPOST
# =====================================================

@reels_bp.route("/api/reels/undo-repost", methods=["POST"])
def undo_repost():

    data = request.get_json() or {}

    result = reel_service().undo_repost(
        data["reel_id"],
        data["user_id"]
    )

    return jsonify(result)
    


# Comments

@reels_bp.route("/api/reels/comments/<int:reel_id>", methods=["GET"])
def get_comments(reel_id):

    comments = reel_service().get_comments(reel_id)

    return jsonify({
        "success": True,
        "comments": comments
    })


@reels_bp.route("/api/reels/comment", methods=["POST"])
def add_comment():

    data = request.get_json() or {}

    result = reel_service().add_comment(
        data["reel_id"],
        data["user_id"],
        data["comment"],
        data.get("parent_comment")
    )

    return jsonify(result)


@reels_bp.route("/api/reels/comment/<int:comment_id>", methods=["PUT"])
def edit_comment(comment_id):

    data = request.get_json() or {}

    result = reel_service().edit_comment(
        comment_id,
        data["user_id"],
        data["comment"]
    )

    return jsonify(result)


@reels_bp.route("/api/reels/comment/<int:comment_id>", methods=["DELETE"])
def delete_comment(comment_id):

    data = request.get_json() or {}

    result = reel_service().delete_comment(
        comment_id,
        data["user_id"]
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
def share_reel():

    data = request.get_json() or {}

    result = reel_service().share_reel(
        data["reel_id"],
        data["user_id"],
        data.get("shared_to", "external")
    )

    return jsonify(result)


@reels_bp.route("/api/reels/copy-link", methods=["POST"])
def copy_link():

    data = request.get_json() or {}

    result = reel_service().copy_link(
        data["reel_id"],
        data["user_id"]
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

    result = reel_service().report_reel(
        data["reel_id"],
        data["user_id"],
        data["reason"]
    )

    return jsonify(result)


# Not Interested

@reels_bp.route("/api/reels/not-interested", methods=["POST"])
def mark_not_interested():

    data = request.get_json() or {}

    result = reel_service().mark_not_interested(
        data["reel_id"],
        data["user_id"]
    )

    return jsonify(result)


# Reel State

@reels_bp.route("/api/reels/state/<int:reel_id>", methods=["GET"])
def get_reel_state(reel_id):

    user_id = request.args.get("user_id", type=int)

    if not user_id:
        return jsonify({
            "success": False,
            "message": "user_id is required."
        }), 400

    reel = reel_service().get_reel_state(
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
