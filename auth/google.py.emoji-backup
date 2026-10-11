from flask import (
    Blueprint,
    redirect,
    url_for,
    session,
    request
)

from auth.oauth import oauth
from utils.database import db

google_bp = Blueprint(
    "google",
    __name__,
    url_prefix="/auth"
)


@google_bp.route("/google")
def google_login():

    print("\n========== GOOGLE LOGIN ==========")
    print("request.url      :", request.url)
    print("request.host     :", request.host)
    print("request.host_url :", request.host_url)
    print("request.scheme   :", request.scheme)
    print("cookies          :", request.cookies)
    print("SESSION BEFORE   :", dict(session))
    print("==================================")

    redirect_uri = url_for(
        "google.google_callback",
        _external=True
    )

    print("redirect_uri     :", redirect_uri)

    return oauth.google.authorize_redirect(
        redirect_uri
    )


@google_bp.route("/callback")
def google_callback():

    print("\n========== GOOGLE CALLBACK ==========")
    print("request.url      :", request.url)
    print("request.host     :", request.host)
    print("request.host_url :", request.host_url)
    print("request.scheme   :", request.scheme)
    print("cookies          :", request.cookies)
    print("SESSION CALLBACK :", dict(session))
    print("=====================================\n")

    token = oauth.google.authorize_access_token()

    google_user = token["userinfo"]

    google_id = google_user["sub"]
    name = google_user.get("name", "")
    email = google_user.get("email", "")
    picture = google_user.get("picture", "")

    conn = db()
    cur = conn.cursor()

    cur.execute(
        """
        SELECT *
        FROM users
        WHERE google_id = %s
        """,
        (google_id,)
    )

    user = cur.fetchone()

    if user:
        session["user"] = user["username"]
        conn.close()
        return redirect(url_for("dashboard"))

    cur.execute(
        """
        SELECT *
        FROM users
        WHERE email = %s
        """,
        (email,)
    )

    user = cur.fetchone()

    if user:

        cur.execute(
            """
            UPDATE users
            SET
                google_id = %s,
                auth_provider = 'google'
            WHERE id = %s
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

    session["google_signup"] = {
        "google_id": google_id,
        "name": name,
        "email": email,
        "picture": picture
    }

    return redirect(url_for("signup"))
