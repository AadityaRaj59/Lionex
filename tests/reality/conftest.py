"""Test fixtures for Lionex Reality.

Database tests need a PostgreSQL server and a role allowed to CREATE DATABASE:

    REALITY_TEST_DATABASE_URL=postgresql://user@host:port/postgres pytest tests/reality

Each run creates its own throwaway database (reality_test_<random>), runs the
existing Lionex schema setup plus Reality's inside it, and drops it at the
end. No existing database is read or written. (A per-schema sandbox is not
possible: models/studio.py's _ensure_column() assumes the 'public' schema.)
Without the variable, DB tests are skipped; pure unit tests still run.
"""

import base64
import io
import os
import secrets
import sys
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import pytest

from tests.reality.helpers import login

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

TEST_DB = os.getenv("REALITY_TEST_DATABASE_URL")
TEST_DB_NAME = f"reality_test_{secrets.token_hex(4)}"


def _database_url(url, name):
    parts = urlsplit(url)
    return urlunsplit(parts._replace(path="/" + name))


@pytest.fixture(scope="session")
def tmp_root(tmp_path_factory):
    return tmp_path_factory.mktemp("reality")


@pytest.fixture(scope="session")
def app(tmp_root):
    if not TEST_DB:
        pytest.skip("REALITY_TEST_DATABASE_URL is not set")

    # SAFETY: the app calls load_dotenv(override=True) at import time, which
    # would replace the test DATABASE_URL with a real .env value. Disable it
    # before anything from the app is imported, then verify below.
    import dotenv
    dotenv.load_dotenv = lambda *args, **kwargs: False
    if "utils.database" in sys.modules or "run" in sys.modules:
        pytest.exit("Lionex modules were imported before the test database was configured.")

    import psycopg

    with psycopg.connect(TEST_DB, autocommit=True) as admin:
        admin.execute(f'CREATE DATABASE "{TEST_DB_NAME}"')

    os.environ.update({
        "DATABASE_URL": _database_url(TEST_DB, TEST_DB_NAME),
        "SECRET_KEY": "reality-test-secret",
        "GROQ_API_KEY": os.getenv("GROQ_API_KEY", "test-placeholder"),
        "OPENAI_API_KEY": os.getenv("OPENAI_API_KEY", "test-placeholder"),
        "LIONEX_AES_KEY": base64.urlsafe_b64encode(b"k" * 32).decode(),
        "LIONEX_ATTACHMENT_AES_KEY": base64.urlsafe_b64encode(b"a" * 32).decode(),
        "UPLOAD_FOLDER": str(tmp_root / "uploads"),
        "REALITY_STORAGE_ROOT": str(tmp_root / "store"),
        "REALITY_REQUIRE_MALWARE_SCAN": "false",
        "REALITY_MIN_IMAGES": "4",
        "REALITY_MIN_VIDEO_SECONDS": "2",
        "REALITY_MAX_ACTIVE_JOBS": "2",
        "ENABLE_REALITY_WORKER": "false",
    })
    os.chdir(REPO)
    import utils.database
    if utils.database.DATABASE_URL != os.environ["DATABASE_URL"]:
        pytest.exit("Refusing to run: the app is not pointed at the throwaway test database.")
    import run
    from extensions import limiter
    from services.reality import start_reality

    with run.app.app_context():
        run.init_db()
        run.create_studio_tables()
    assert start_reality(run.app) is True
    run.app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
    limiter.enabled = False
    yield run.app

    import utils.database
    from psycopg import sql
    # Close anything the app left open, then drop only the database we created.
    with psycopg.connect(TEST_DB, autocommit=True) as admin:
        admin.execute("SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                      "WHERE datname = %s AND pid <> pg_backend_pid()", (TEST_DB_NAME,))
        admin.execute(sql.SQL("DROP DATABASE IF EXISTS {}").format(sql.Identifier(TEST_DB_NAME)))


@pytest.fixture
def alice(app):
    return login(app, "alice_" + secrets.token_hex(3))


@pytest.fixture
def bob(app):
    return login(app, "bob_" + secrets.token_hex(3))


@pytest.fixture
def project(alice):
    response = alice.post("/reality/api/projects", json={"title": "Test bedroom", "space_type": "bedroom"})
    assert response.status_code == 201, response.get_json()
    return response.get_json()["project"]
