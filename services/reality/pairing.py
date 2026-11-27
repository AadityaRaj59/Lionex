"""Headset pairing: connect a standalone VR headset without typing a long key.

Flow (similar to a TV "device code" sign-in):
  1. Headset  POST /reality/api/client/pair/start  -> {code: "K7QF-9MZD", device_secret, expires_in}
     The headset shows the code. The device secret never leaves the headset.
  2. User     enters the code in Reality Studio (signed in, CSRF-protected), which
     binds it to that user and project.
  3. Headset  POST /reality/api/client/pair/poll {device_secret} until it receives a
     normal short-lived, project-scoped client token. Delivered once only.

Security: codes come from a 31-character alphabet without look-alikes
(31^8 ≈ 8.5e11 combinations), expire after 10 minutes, are stored hashed,
can be claimed once, and the claim endpoint is rate-limited per user.
"""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # no 0/O, 1/I/L
CODE_LENGTH = 8
TTL = timedelta(minutes=10)
MAX_PENDING = 2000  # global cap on unexpired, unclaimed codes (abuse guard)


class PairingError(Exception):
    def __init__(self, message, status=400, code="pairing_error"):
        self.status, self.code = status, code
        super().__init__(message)


def _hash(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def normalize_code(raw):
    code = "".join(ch for ch in (raw or "").upper() if ch.isalnum())
    if len(code) != CODE_LENGTH or any(ch not in ALPHABET for ch in code):
        raise PairingError("Enter the 8-character code shown in the headset.", 422, "invalid_code")
    return code


def display_code(code):
    return f"{code[:4]}-{code[4:]}"


def start(conn, device_label=""):
    conn.execute("DELETE FROM reality_pairings WHERE expires_at < NOW() - INTERVAL '1 day'")
    pending = conn.execute(
        "SELECT COUNT(*) AS n FROM reality_pairings WHERE claimed_at IS NULL AND expires_at > NOW()"
    ).fetchone()["n"]
    if pending >= MAX_PENDING:
        raise PairingError("Too many pairing requests right now. Try again in a few minutes.", 429, "busy")
    code = "".join(secrets.choice(ALPHABET) for _ in range(CODE_LENGTH))
    device_secret = secrets.token_urlsafe(32)
    expires = datetime.now(timezone.utc) + TTL
    conn.execute(
        "INSERT INTO reality_pairings (code_hash, device_secret_hash, device_label, expires_at) "
        "VALUES (%s, %s, %s, %s)",
        (_hash(code), _hash(device_secret), (device_label or "")[:60], expires),
    )
    return {"code": display_code(code), "device_secret": device_secret, "expires_in": int(TTL.total_seconds())}


def claim(conn, raw_code, owner, project_row):
    code = normalize_code(raw_code)
    row = conn.execute(
        "UPDATE reality_pairings SET owner = %s, project_id = %s, claimed_at = NOW() "
        "WHERE code_hash = %s AND claimed_at IS NULL AND expires_at > NOW() "
        "RETURNING device_label",
        (owner, project_row["id"], _hash(code)),
    ).fetchone()
    if row is None:
        raise PairingError("That code is wrong, expired or already used. Check the headset for a new code.",
                           404, "code_not_found")
    return {"device_label": row["device_label"]}


def poll(conn, device_secret):
    """Returns None while pending, or (owner, project_public_id) exactly once."""
    if not isinstance(device_secret, str) or len(device_secret) < 20:
        raise PairingError("Invalid pairing request.", 400, "invalid_request")
    row = conn.execute(
        """
        SELECT p.id, p.owner, p.claimed_at, p.delivered_at, p.expires_at < NOW() AS expired,
               pr.public_id AS project_public_id, pr.archived_at
        FROM reality_pairings p LEFT JOIN reality_projects pr ON pr.id = p.project_id
        WHERE p.device_secret_hash = %s
        FOR UPDATE OF p
        """,
        (_hash(device_secret),),
    ).fetchone()
    if row is None or row["delivered_at"] is not None:
        raise PairingError("This pairing is no longer valid. Start again.", 410, "pairing_gone")
    if row["claimed_at"] is None:
        if row["expired"]:
            raise PairingError("The code expired. Start again for a new code.", 410, "pairing_expired")
        return None
    if row["archived_at"] is not None:
        raise PairingError("That project is archived.", 410, "project_archived")
    conn.execute("UPDATE reality_pairings SET delivered_at = NOW() WHERE id = %s", (row["id"],))
    return row["owner"], row["project_public_id"]
