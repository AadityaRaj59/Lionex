from pathlib import Path
import base64
import json
import os
import re
import secrets
import ssl
import urllib.error
import urllib.parse
import urllib.request

from dotenv import load_dotenv

load_dotenv(".env", override=True)

BASE = "http://127.0.0.1:5000"

EXCLUDED_DIRS = {
    ".git",
    "venv",
    ".venv",
    "__pycache__",
    "llama.cpp",
    "node_modules",
    "build",
    "dist",
}

SOURCE_EXTENSIONS = {
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".html",
    ".css",
    ".scss",
}

passed = 0
failed = 0
warnings = 0


def section(title):
    print()
    print("=" * 60)
    print(title)
    print("=" * 60)


def test(name, condition, detail=""):
    global passed, failed

    if condition:
        passed += 1
        print(f"✅ {name}")
    else:
        failed += 1
        print(f"❌ {name}")

    if detail:
        print(f"   {detail}")


def warn(name, detail=""):
    global warnings

    warnings += 1
    print(f"⚠️ {name}")

    if detail:
        print(f"   {detail}")


def request(path, method="GET", data=None, headers=None):
    headers = headers or {}

    url = BASE + path

    body = None

    if data is not None:
        body = json.dumps(data).encode()

        headers.setdefault(
            "Content-Type",
            "application/json"
        )

    req = urllib.request.Request(
        url,
        data=body,
        headers=headers,
        method=method,
    )

    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            response_body = response.read(
                1024 * 1024
            ).decode(
                "utf-8",
                errors="ignore"
            )

            return {
                "status": response.status,
                "headers": dict(response.headers),
                "body": response_body,
            }

    except urllib.error.HTTPError as e:
        try:
            response_body = e.read(
                1024 * 1024
            ).decode(
                "utf-8",
                errors="ignore"
            )
        except Exception:
            response_body = ""

        return {
            "status": e.code,
            "headers": dict(e.headers),
            "body": response_body,
        }

    except Exception as e:
        return {
            "status": None,
            "headers": {},
            "body": "",
            "error": str(e),
        }


def source_files():
    for path in Path(".").rglob("*"):

        if not path.is_file():
            continue

        if any(
            part in EXCLUDED_DIRS
            for part in path.parts
        ):
            continue

        if path.suffix.lower() not in SOURCE_EXTENSIONS:
            continue

        yield path


section("1. AES-256-GCM CONFIGURATION")

key = os.getenv("LIONEX_AES_KEY")

test(
    "LIONEX_AES_KEY exists",
    bool(key),
    "Key loaded from environment"
    if key
    else "Missing LIONEX_AES_KEY"
)

if key:
    try:
        raw = base64.urlsafe_b64decode(key)

        test(
            "AES key is 256-bit",
            len(raw) == 32,
            f"{len(raw)} raw bytes"
        )

    except Exception as e:
        test(
            "AES key is valid base64",
            False,
            repr(e)
        )


section("2. ENCRYPTION SERVICE")

try:
    from services.encryption_service import (
        encrypt_text,
        decrypt_text,
    )

    plaintext = "Lionex security test 🔐 123"

    encrypted = encrypt_text(plaintext)

    test(
        "Encryption produces ciphertext",
        bool(encrypted),
        f"Ciphertext length: {len(encrypted)}"
    )

    test(
        "Ciphertext differs from plaintext",
        encrypted != plaintext
    )

    decrypted = decrypt_text(encrypted)

    test(
        "Decrypt returns original plaintext",
        decrypted == plaintext,
        f"Result: {decrypted}"
    )

    encrypted_again = encrypt_text(plaintext)

    test(
        "Encryption is randomized",
        encrypted != encrypted_again,
        "Same plaintext produced different ciphertext"
    )

    try:
        raw = bytearray(
            base64.urlsafe_b64decode(encrypted)
        )

        raw[-1] ^= 1

        tampered = base64.urlsafe_b64encode(
            bytes(raw)
        ).decode()

        decrypt_text(tampered)

        test(
            "Tampered ciphertext rejected",
            False,
            "Tampering was accepted"
        )

    except Exception:
        test(
            "Tampered ciphertext rejected",
            True,
            "Authentication failure detected"
        )

except Exception as e:

    test(
        "Encryption service available",
        False,
        repr(e)
    )


section("3. DATABASE MESSAGE ENCRYPTION")

try:
    from utils.database import get_db
    from services.encryption_service import decrypt_text

    with get_db() as conn:

        rows = conn.execute("""
            SELECT id, sender, receiver, content
            FROM messages
            ORDER BY id DESC
            LIMIT 20
        """).fetchall()

    successful = 0
    failed_rows = []

    for row in rows:

        try:
            decrypt_text(row["content"])
            successful += 1

        except Exception:
            failed_rows.append(row["id"])

    test(
        "Recent messages decrypt successfully",
        len(failed_rows) == 0,
        f"{successful} passed / "
        f"{len(failed_rows)} failed"
    )

    print(
        f"   Messages checked: {len(rows)}"
    )

except Exception as e:

    test(
        "Database encryption scan",
        False,
        repr(e)
    )


section("4. PLAINTEXT MESSAGE CHECK")

try:

    plaintext_hits = []

    with get_db() as conn:

        rows = conn.execute("""
            SELECT id, content
            FROM messages
            ORDER BY id DESC
            LIMIT 50
        """).fetchall()

    for row in rows:

        content = row["content"] or ""

        try:
            decrypted = decrypt_text(content)

            if decrypted == content:
                plaintext_hits.append(row["id"])

        except Exception:
            pass

    test(
        "No obvious plaintext message storage",
        len(plaintext_hits) == 0,
        (
            "No plaintext records detected"
            if not plaintext_hits
            else f"Possible plaintext IDs: {plaintext_hits}"
        )
    )

except Exception as e:

    test(
        "Plaintext database scan",
        False,
        repr(e)
    )


section("5. ENVIRONMENT / SECRET LEAK CHECK")

env_file = Path(".env")

test(
    ".env exists",
    env_file.exists()
)

if env_file.exists():

    result = os.system(
        "git ls-files --error-unmatch .env "
        "> /dev/null 2>&1"
    )

    test(
        ".env is NOT tracked by Git",
        result != 0
    )

    try:

        import subprocess

        result = subprocess.run(
            [
                "git",
                "check-ignore",
                "-q",
                ".env"
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )

        test(
            ".env is ignored by Git",
            result.returncode == 0,
            (
                "Git ignore rule detected"
                if result.returncode == 0
                else "Git does not ignore .env"
            )
        )

    except Exception as e:

        test(
            ".env ignore check",
            False,
            repr(e)
        )


section("6. LIONEX SOURCE SECRET SCAN")

secret_patterns = [
    r"LIONEX_AES_KEY\s*=\s*['\"]?[A-Za-z0-9_\-+/=]{20,}",
    r"OPENAI_API_KEY\s*=\s*['\"]?[A-Za-z0-9_\-]{20,}",
    r"GROQ_API_KEY\s*=\s*['\"]?[A-Za-z0-9_\-]{20,}",
    r"STRIPE_SECRET_KEY\s*=\s*['\"]?[A-Za-z0-9_\-]{20,}",
    r"SECRET_KEY\s*=\s*['\"][^'\"]{12,}['\"]",
]

found = []

for path in source_files():

    if path.name == ".env":
        continue

    try:
        text = path.read_text(
            encoding="utf-8",
            errors="ignore"
        )
    except Exception:
        continue

    for pattern in secret_patterns:

        if re.search(pattern, text):

            found.append(
                (
                    str(path),
                    pattern
                )
            )

test(
    "No obvious hardcoded secrets",
    len(found) == 0,
    (
        "No obvious secret values detected"
        if not found
        else str(found)
    )
)


section("7. ENVIRONMENT VARIABLE USAGE")

expected_env_users = {
    "run.py",
    "app.py",
    "config/settings.py",
    "ai/inference.py",
    "ai/groq_api.py",
    "ai/memory.py",
    "ai/openai_api.py",
    "services/encryption_service.py",
    "services/image_generation_service.py",
    "services/reel_service.py",
    "utils/database.py",
}

env_patterns = (
    "os.getenv(",
    "os.environ.get(",
    "os.environ[",
)

found_env_users = set()

for path in source_files():

    try:
        text = path.read_text(
            encoding="utf-8",
            errors="ignore"
        )
    except Exception:
        continue

    if any(
        pattern in text
        for pattern in env_patterns
    ):
        found_env_users.add(str(path))


unexpected = (
    found_env_users
    - expected_env_users
)

test(
    "Environment/config usage is expected",
    len(unexpected) == 0,
    (
        "Expected environment/config usage found: "
        + str(sorted(found_env_users))
        if not unexpected
        else
        "Unexpected environment variable usage: "
        + str(sorted(unexpected))
    )
)


section("8. LOCAL SERVER SECURITY")

response = request("/")

test(
    "Local server reachable",
    response["status"] is not None,
    f"HTTP {response['status']}"
)

root = request("/root")

test(
    "Root route does not expose admin page",
    root["status"] in {401, 403, 404},
    f"HTTP {root['status']}"
)

for route in [
    "/root/users",
    "/root/payments",
    "/root/moderation",
]:

    response = request(route)

    test(
        f"Protected route: {route}",
        response["status"] in {401, 403, 404},
        f"HTTP {response['status']}"
    )


section("9. AUTHENTICATION BYPASS CHECK")

protected_routes = [
    "/dashboard",
    "/chat",
    "/my-ai",
    "/studio",
    "/notifications",
    "/root/users",
    "/root/payments",
]

for route in protected_routes:

    response = request(route)

    status = response["status"]

    test(
        f"Unauthenticated access blocked: {route}",
        status in {401, 302, 303, 403, 404},
        f"HTTP {status}"
    )


section("10. IDOR / BOLA PROBES")

idor_routes = [
    "/api/messages/1",
    "/api/messages/admin",
    "/profile/admin",
    "/root/user/admin",
    "/root/user/admin/messages",
    "/root/user/admin/posts",
]

for route in idor_routes:

    response = request(route)

    body = response["body"].lower()

    leaked = any(
        marker in body
        for marker in [
            "password",
            "password_hash",
            "secret_key",
            "api_key",
            "access_token",
            "refresh_token",
        ]
    )

    test(
        f"No obvious sensitive data leak: {route}",
        not leaked,
        f"HTTP {response['status']}"
    )


section("11. SECURITY HEADERS")

response = request("/")

headers = {
    key.lower(): value
    for key, value in response["headers"].items()
}

security_headers = {
    "x-content-type-options": "nosniff",
    "x-frame-options": None,
    "content-security-policy": None,
    "referrer-policy": None,
}

for header, expected in security_headers.items():

    value = headers.get(header)

    if expected:
        condition = value == expected
    else:
        condition = bool(value)

    test(
        f"Security header: {header}",
        condition,
        value or "MISSING"
    )


section("12. DEBUG / TRACEBACK DISCLOSURE")

probe_paths = [
    "/does-not-exist",
    "/api/messages/%00",
    "/profile/%00",
]

for path in probe_paths:

    response = request(path)

    body = response["body"].lower()

    traceback_exposed = any(
        marker in body
        for marker in [
            "traceback (most recent call last)",
            "werkzeug debugger",
            "debugger pin",
            "file \"",
        ]
    )

    test(
        f"No traceback disclosure: {path}",
        not traceback_exposed,
        f"HTTP {response['status']}"
    )


section("13. METHOD SECURITY")

for route in [
    "/",
    "/dashboard",
    "/root",
    "/root/users",
]:

    response = request(
        route,
        method="TRACE"
    )

    test(
        f"TRACE disabled: {route}",
        response["status"] in {
            400,
            401,
            403,
            404,
            405,
        },
        f"HTTP {response['status']}"
    )


section("14. CORS CHECK")

response = request(
    "/",
    headers={
        "Origin": "https://evil.example"
    }
)

allow_origin = next(
    (
        value
        for key, value
        in response["headers"].items()
        if key.lower() == "access-control-allow-origin"
    ),
    None
)

test(
    "No wildcard CORS exposure",
    allow_origin != "*",
    allow_origin or "No wildcard CORS header"
)


section("15. API DOCUMENTATION EXPOSURE")

for route in [
    "/apidocs/",
    "/apispec_1.json",
]:

    response = request(route)

    if response["status"] == 200:
        warn(
            f"API documentation exposed: {route}",
            "Review whether this should be public."
        )
    else:
        test(
            f"API documentation not publicly exposed: {route}",
            True,
            f"HTTP {response['status']}"
        )


section("16. PATH TRAVERSAL PROBES")

traversal_paths = [
    "/static/../.env",
    "/static/../../.env",
    "/../.env",
]

for path in traversal_paths:

    response = request(path)

    body = response["body"]

    leaked = (
        "LIONEX_AES_KEY" in body
        or "SECRET_KEY" in body
        or "OPENAI_API_KEY" in body
    )

    test(
        f"Path traversal does not expose secrets: {path}",
        not leaked,
        f"HTTP {response['status']}"
    )


section("17. COMMON SECRET RESPONSE LEAKS")

secret_markers = [
    "LIONEX_AES_KEY",
    "OPENAI_API_KEY",
    "GROQ_API_KEY",
    "STRIPE_SECRET_KEY",
    "DATABASE_URL",
    "SECRET_KEY",
]

for route in [
    "/",
    "/dashboard",
    "/api/ping",
    "/root",
    "/apidocs/",
]:

    response = request(route)

    leaks = [
        marker
        for marker in secret_markers
        if marker in response["body"]
    ]

    test(
        f"No secret names exposed: {route}",
        not leaks,
        str(leaks) if leaks else "No secret markers"
    )


section("18. BASIC INPUT ROBUSTNESS")

payloads = [
    "'",
    "\"",
    "<script>alert(1)</script>",
    "../../etc/passwd",
    "{{7*7}}",
]

for payload in payloads:

    encoded = urllib.parse.quote(
        payload,
        safe=""
    )

    response = request(
        "/profile/" + encoded
    )

    body = response["body"].lower()

    server_error = response["status"] in {
        500,
        502,
        503,
    }

    traceback = (
        "traceback (most recent call last)"
        in body
    )

    test(
        f"Input handled safely: {payload[:20]}",
        not server_error and not traceback,
        f"HTTP {response['status']}"
    )


section("19. SESSION COOKIE SECURITY")

response = request("/")

set_cookie = next(
    (
        value
        for key, value
        in response["headers"].items()
        if key.lower() == "set-cookie"
    ),
    ""
)

if set_cookie:

    cookie_lower = set_cookie.lower()

    test(
        "Session cookie has HttpOnly",
        "httponly" in cookie_lower,
        set_cookie
    )

    test(
        "Session cookie has SameSite",
        "samesite=" in cookie_lower,
        set_cookie
    )

else:

    warn(
        "No Set-Cookie observed",
        "A session may not have been created on this route."
    )


section("20. GIT SECURITY")

git_result = os.system(
    "git ls-files --error-unmatch .env "
    "> /dev/null 2>&1"
)

test(
    ".env is not tracked by Git",
    git_result != 0
)


section("21. LOCALHOST-ONLY SAFETY CHECK")

test(
    "Security checker targets localhost only",
    BASE.startswith(
        "http://127.0.0.1"
    )
)


section("FINAL RESULT")

print()
print(f"Tests passed : {passed}")
print(f"Tests failed : {failed}")
print(f"Warnings     : {warnings}")
print(f"Tests total  : {passed + failed}")

print()

if failed == 0:
    print(
        "🟢 No failures detected by this local security suite."
    )
else:
    print(
        "🔴 SECURITY FINDINGS DETECTED"
    )

print()
print(
    "Note: Passing this checker does NOT prove Lionex is secure."
)
print(
    "It identifies common weaknesses that should be manually reviewed."
)
