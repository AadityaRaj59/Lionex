"""Short-lived signed tokens for the Unity client and asset download links.

Tokens are signed with the app SECRET_KEY via itsdangerous (already a Flask
dependency), carry an expiry, and are scoped to one owner and one project.
They grant only the Reality client endpoints; they are not Lionex sessions.
"""

from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

CLIENT_SALT = "lionex.reality.client.v1"
DOWNLOAD_SALT = "lionex.reality.download.v1"
CLIENT_SCOPES = ("scene:read", "scene:write", "assets:read")


class TokenError(Exception):
    pass


def _serializer(secret, salt):
    if not secret:
        raise TokenError("SECRET_KEY is not configured")
    return URLSafeTimedSerializer(secret, salt=salt)


def issue_client_token(secret, owner, project_public_id, scopes=CLIENT_SCOPES):
    return _serializer(secret, CLIENT_SALT).dumps(
        {"u": owner, "p": project_public_id, "s": list(scopes)}
    )


def verify_client_token(secret, token, max_age):
    try:
        data = _serializer(secret, CLIENT_SALT).loads(token, max_age=max_age)
    except SignatureExpired:
        raise TokenError("Token expired")
    except BadSignature:
        raise TokenError("Invalid token")
    if not isinstance(data, dict) or not {"u", "p", "s"} <= set(data):
        raise TokenError("Invalid token")
    return data


def issue_download_token(secret, owner, asset_public_id):
    return _serializer(secret, DOWNLOAD_SALT).dumps({"u": owner, "a": asset_public_id})


def verify_download_token(secret, token, max_age):
    try:
        data = _serializer(secret, DOWNLOAD_SALT).loads(token, max_age=max_age)
    except (SignatureExpired, BadSignature):
        raise TokenError("Invalid or expired link")
    return data
