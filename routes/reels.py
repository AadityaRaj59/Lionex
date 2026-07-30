from flask import Blueprint, render_template, session, redirect, url_for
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

    return render_template(
        "reels.html",
        user=session["user"],
        reels=reels
    )
