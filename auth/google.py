from flask import Blueprint, redirect, url_for, session
from auth.oauth import oauth
from utils.database import db

google_bp = Blueprint(
    "google",
    __name__,
    url_prefix="/auth"
)


@google_bp.route("/google")
def google_login():
    """
    Redirect user to Google OAuth.
    """

    redirect_uri = (
        "https://nitty-microchemical-teodora.ngrok-free.dev/auth/callback"
    )

    return oauth.google.authorize_redirect(
        redirect_uri
    )


@google_bp.route("/callback")
def google_callback():
    """
    Google OAuth callback.
    """

    token = oauth.google.authorize_access_token()

    google_user = token["userinfo"]

    google_id = google_user["sub"]
    name = google_user.get("name", "")
    email = google_user.get("email", "")
    picture = google_user.get("picture", "")

    conn = db()
    cur = conn.cursor()

    # Check if this Google account already exists
    cur.execute(
        """
        SELECT *
        FROM users
        WHERE google_id = ?
        """,
        (google_id,)
    )

    user = cur.fetchone()

    # Existing Google user → Login
    if user:
        session["user"] = user["username"]
        conn.close()
        return redirect(url_for("dashboard"))

    # Check if email already exists
    cur.execute(
        """
        SELECT *
        FROM users
        WHERE email = ?
        """,
        (email,)
    )

    user = cur.fetchone()

    # Existing email account → Link Google
    if user:

        cur.execute(
            """
            UPDATE users
            SET
                google_id = ?,
                auth_provider = 'google'
            WHERE id = ?
            """,
            (
                google_id,
                user["id"]
            )
        )

        conn.commit()

        session["user"] = user["username"]

        conn.close()

        return redirect(url_for("dashboard"))

    conn.close()

    # First-time Google user
    # Store Google data temporarily
    session["google_signup"] = {
        "google_id": google_id,
        "name": name,
        "email": email,
        "picture": picture
    }

    # Redirect to normal signup page
    return redirect(url_for("signup"))
