import base64
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(".env", override=True)

ROOT = Path(__file__).resolve().parent

SOURCE_DIRS = [
    "ai",
    "auth",
    "backend",
    "config",
    "core",
    "middleware",
    "models",
    "root",
    "routes",
    "security",
    "services",
    "utils",
]

SOURCE_FILES = [
    "app.py",
    "run.py",
]

ALLOWED_EXTENSIONS = {
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".html",
    ".css",
    ".scss",
    ".json",
    ".yml",
    ".yaml",
}

SECRET_PATTERNS = [
    r"LIONEX_AES_KEY\s*=\s*['\"][A-Za-z0-9_\-+/=]{20,}['\"]",
    r"OPENAI_API_KEY\s*=\s*['\"][A-Za-z0-9_\-]{20,}['\"]",
    r"GROQ_API_KEY\s*=\s*['\"][A-Za-z0-9_\-]{20,}['\"]",
    r"STRIPE_SECRET_KEY\s*=\s*['\"][A-Za-z0-9_\-]{20,}['\"]",
    r"SECRET_KEY\s*=\s*['\"][^'\"]{16,}['\"]",
]

PLAINTEXT_SECRET_ASSIGNMENTS = [
    r"LIONEX_AES_KEY\s*=\s*(?!os\.getenv|os\.environ|getenv)",
    r"OPENAI_API_KEY\s*=\s*(?!os\.getenv|os\.environ|getenv)",
    r"GROQ_API_KEY\s*=\s*(?!os\.getenv|os\.environ|getenv)",
    r"STRIPE_SECRET_KEY\s*=\s*(?!os\.getenv|os\.environ|getenv)",
]

TEST_RESULTS = []

def section(title):
    print()
    print("=" * 60)
    print(title)
    print("=" * 60)


def test(name, passed, detail=None):
    TEST_RESULTS.append(passed)

    symbol = "✅" if passed else "❌"

    print(f"{symbol} {name}")

    if detail:
        print(f"   {detail}")


def lionex_source_files():
    files = []

    for filename in SOURCE_FILES:
        path = ROOT / filename

        if path.is_file():
            files.append(path)

    for directory in SOURCE_DIRS:
        base = ROOT / directory

        if not base.is_dir():
            continue

        for path in base.rglob("*"):
            if not path.is_file():
                continue

            if path.suffix.lower() not in ALLOWED_EXTENSIONS:
                continue

            files.append(path)

    return sorted(set(files))


def read_source(path):
    try:
        return path.read_text(
            encoding="utf-8",
            errors="ignore"
        )
    except Exception:
        return ""


section("1. AES-256-GCM CONFIGURATION")

key = os.getenv("LIONEX_AES_KEY")

test(
    "LIONEX_AES_KEY exists",
    bool(key),
    "Key loaded from .env" if key else "Key missing"
)

raw_key = None

if key:
    try:
        raw_key = base64.urlsafe_b64decode(key)

        test(
            "AES key is 256-bit",
            len(raw_key) == 32,
            f"{len(raw_key)} raw bytes"
        )

    except Exception as e:
        test(
            "AES key is valid Base64",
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

    ciphertext = encrypt_text(plaintext)

    test(
        "Encryption produces ciphertext",
        bool(ciphertext),
        f"Ciphertext length: {len(ciphertext)}"
    )

    test(
        "Ciphertext is not plaintext",
        ciphertext != plaintext
    )

    decrypted = decrypt_text(ciphertext)

    test(
        "Decrypt returns original plaintext",
        decrypted == plaintext,
        f"Result: {decrypted}"
    )

    ciphertext_2 = encrypt_text(plaintext)

    test(
        "Randomized encryption / unique ciphertext",
        ciphertext != ciphertext_2,
        "Same plaintext produced different ciphertext"
    )

    tampered = ciphertext[:-2] + (
        "AA" if ciphertext[-2:] != "AA" else "BB"
    )

    try:
        decrypt_text(tampered)

        test(
            "Tampered ciphertext rejected",
            False,
            "Tampered data decrypted successfully"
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

    with get_db() as conn:
        rows = conn.execute("""
            SELECT id, sender, receiver, content
            FROM messages
            ORDER BY id DESC
            LIMIT 20
        """).fetchall()

    passed = 0
    failed = []

    for row in rows:
        try:
            decrypt_text(row["content"])
            passed += 1

        except Exception:
            failed.append(row["id"])

    test(
        "Recent messages decrypt successfully",
        len(failed) == 0,
        f"{passed} passed / {len(failed)} failed"
    )

    print(f"   Messages checked: {len(rows)}")

except Exception as e:
    test(
        "Database message encryption test",
        False,
        repr(e)
    )


section("4. DATABASE DOES NOT CONTAIN PLAINTEXT")

try:
    plaintext_hits = []

    with get_db() as conn:
        rows = conn.execute("""
            SELECT id, content
            FROM messages
            ORDER BY id DESC
            LIMIT 20
        """).fetchall()

    for row in rows:
        content = row["content"]

        if not content:
            continue

        try:
            decrypt_text(content)

        except Exception:
            plaintext_hits.append(row["id"])

    test(
        "No obvious legacy/plaintext messages",
        len(plaintext_hits) == 0,
        (
            f"Failed IDs: {plaintext_hits}"
            if plaintext_hits
            else "All tested records decrypt"
        )
    )

except Exception as e:
    test(
        "Plaintext database scan",
        False,
        repr(e)
    )


section("5. ENVIRONMENT / SECRET LEAK CHECK")

env_file = ROOT / ".env"

test(
    ".env exists",
    env_file.exists()
)

try:
    result = subprocess.run(
        [
            "git",
            "ls-files",
            "--error-unmatch",
            ".env",
        ],
        cwd=ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    test(
        ".env is NOT tracked by Git",
        result.returncode != 0
    )

except Exception as e:
    test(
        "Git .env tracking check",
        False,
        repr(e)
    )


try:
    gitignore = (ROOT / ".gitignore").read_text(
        encoding="utf-8",
        errors="ignore"
    )

    ignored = any(
        line.strip() == ".env"
        for line in gitignore.splitlines()
    )

    test(
        ".env is explicitly ignored",
        ignored
    )

except Exception as e:
    test(
        ".gitignore check",
        False,
        repr(e)
    )


section("6. LIONEX SOURCE SECRET SCAN")

files = lionex_source_files()

print(f"Source files scanned: {len(files)}")

found = []

for path in files:

    if path.name == "security_test.py":
        continue

    text = read_source(path)

    if not text:
        continue

    for pattern in SECRET_PATTERNS:

        if re.search(pattern, text):
            found.append(
                (
                    str(path.relative_to(ROOT)),
                    pattern
                )
            )

test(
    "No obvious hardcoded secrets",
    len(found) == 0,
    (
        str(found)
        if found
        else "No hardcoded secret values detected"
    )
)


section("7. SOURCE ENVIRONMENT VARIABLE USAGE")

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

env_usage_patterns = (
    "os.getenv(",
    "os.environ.get(",
    "os.environ[",
)

source_roots = [
    Path("ai"),
    Path("auth"),
    Path("backend"),
    Path("config"),
    Path("core"),
    Path("middleware"),
    Path("models"),
    Path("root"),
    Path("routes"),
    Path("security"),
    Path("services"),
    Path("utils"),
    Path("run.py"),
    Path("app.py"),
]

found_env_users = set()

for source_root in source_roots:

    paths = (
        [source_root]
        if source_root.is_file()
        else source_root.rglob("*")
    )

    for path in paths:

        if not path.is_file():
            continue

        if "__pycache__" in path.parts:
            continue

        if path.suffix.lower() not in {
            ".py",
            ".js",
            ".jsx",
            ".ts",
            ".tsx",
        }:
            continue

        try:
            source = path.read_text(
                encoding="utf-8",
                errors="ignore"
            )
        except Exception:
            continue

        if any(
            pattern in source
            for pattern in env_usage_patterns
        ):
            found_env_users.add(str(path))


unexpected_env_users = (
    found_env_users - expected_env_users
)

test(
    "Secrets are loaded through environment/config",
    len(unexpected_env_users) == 0,
    (
        "Expected environment/config usage found: "
        + str(sorted(found_env_users))
        if not unexpected_env_users
        else
        "Unexpected environment variable usage: "
        + str(sorted(unexpected_env_users))
    )
)


section("8. LOCAL SERVER SECURITY")

BASE = "http://127.0.0.1:5000"

def request(path):
    try:
        response = urllib.request.urlopen(
            BASE + path,
            timeout=5
        )
        return response.status

    except urllib.error.HTTPError as e:
        return e.code

    except Exception as e:
        print(
            f"Request error for {path}: {e}"
        )
        return None


status = request("/")

test(
    "Local server reachable",
    status is not None,
    f"HTTP {status}"
    if status is not None
    else "Server unreachable"
)


root_status = request("/root")

test(
    "Root route does not expose unauthenticated admin page",
    root_status in {401, 403, 404},
    f"HTTP {root_status}"
)


protected_root_routes = [
    "/root/users",
    "/root/payments",
]


for route in protected_root_routes:

    status = request(route)

    test(
        f"Protected route: {route}",
        status in {401, 403, 404},
        f"HTTP {status}"
    )


section("9. BASIC API SECURITY")

protected_paths = [
    "/api/messages/test",
    "/root/users",
    "/root/payments",
    "/root/moderation",
]

for path in protected_paths:

    status, body = request(path)

    if status is None:
        print(f"⚠️ {path}: server unavailable")
        continue

    passed = status in {302, 401, 403, 404}

    test(
        f"Protected route: {path}",
        passed,
        f"HTTP {status}"
    )


section("10. GIT SECURITY")

try:

    tracked_env = subprocess.run(
        [
            "git",
            "ls-files",
            ".env",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )

    test(
        "No .env in Git index",
        not tracked_env.stdout.strip()
    )

except Exception as e:

    test(
        "Git security check",
        False,
        repr(e)
    )


section("11. FINAL RESULT")

passed = sum(TEST_RESULTS)
total = len(TEST_RESULTS)
failed = total - passed

print()
print(f"Tests passed : {passed}")
print(f"Tests failed : {failed}")
print(f"Tests total  : {total}")

print()

if failed == 0:
    print("🟢 LIONEX SECURITY CHECK PASSED")
else:
    print("🟡 LIONEX SECURITY CHECK COMPLETED WITH FINDINGS")
    print("Review the ❌ checks above.")

print()
