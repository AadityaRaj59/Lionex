from flask import Blueprint, render_template, session, redirect, url_for

reels_bp = Blueprint("reels", __name__)

@reels_bp.route("/reels")
def reels():

    if "user" not in session:
        return redirect(url_for("login"))

    return render_template(
        "reels.html",
        user=session["user"]
    )
