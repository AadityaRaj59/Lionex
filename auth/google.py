from flask import Blueprint, redirect, url_for, session
from auth.oauth import oauth

google_bp = Blueprint(
    "google",
    __name__,
    url_prefix="/auth"
)

@google_bp.route("/google")
def google_login():
    redirect_uri = url_for(
        "google.google_callback",
        _external=True
    )
    print("Redirect URI:", redirect_uri)
    return oauth.google.authorize_redirect(redirect_uri)

@google_bp.route("/callback")
def google_callback():
    token = oauth.google.authorize_access_token()
    user = token["userinfo"]

    session["user"] = user["email"]

    return redirect(url_for("dashboard"))
