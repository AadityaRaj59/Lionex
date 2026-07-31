from flask import (
    Blueprint,
    render_template,
    session,
    redirect,
    url_for,
    request,
    jsonify
)

from services.reel_service import ReelService

reels_bp = Blueprint("reels", __name__)

@reels_bp.route("/reels")
def reels():

    if "user" not in session:
        return redirect(url_for("login"))

    reel_service = ReelService("users.db")

    user_id = reel_service.get_user_id(
        session["user"]
    )

    reels = reel_service.get_reels(
        user_id=user_id,
        limit=20,
        offset=0
    )

    rreturn render_template(
        "reels.html",
        user=session["user"],
        reels=reels,
        active_page="reels"
    )
    
@reels_bp.route("/api/reels/like", methods=["POST"])
def like_reel():

    if "user" not in session:
        return jsonify({"success": False}), 401

    data = request.get_json()

    reel_id = data.get("reel_id")

    service = ReelService("users.db")

    user_id = service.get_user_id(session["user"])

    return jsonify(
        service.like_reel(reel_id, user_id)
    )
    
@reels_bp.route("/api/reels/view", methods=["POST"])
def add_view():

    if "user" not in session:
        return jsonify({"success": False}), 401

    data = request.get_json()

    reel_id = data.get("reel_id")

    service = ReelService("users.db")

    user_id = service.get_user_id(session["user"])

    service.add_view(reel_id, user_id)

    return jsonify({
        "success": True
    })
    
@reels_bp.route("/api/reels/unlike", methods=["POST"])
def unlike_reel():

    if "user" not in session:
        return jsonify({"success": False}), 401

    data = request.get_json()

    reel_id = data.get("reel_id")

    service = ReelService("users.db")

    user_id = service.get_user_id(session["user"])

    return jsonify(
        service.unlike_reel(reel_id, user_id)
    )
    

