"""Database access for Lionex Reality.

Every read that takes a public id also takes the owner and filters on it,
so another user's project is indistinguishable from a missing one (callers
answer 404, not 403).

Functions take an open psycopg connection; the caller owns the transaction
(use utils.database.get_db()).
"""

from psycopg.types.json import Jsonb

from services.reality import scene as scene_ops
from services.reality.storage import new_public_id

ACTIVE_JOB_STATES = ("queued", "preprocessing", "submitted", "processing")
TERMINAL_JOB_STATES = ("succeeded", "failed", "cancelled", "blocked")


class LimitExceeded(Exception):
    pass


class RevisionConflict(Exception):
    def __init__(self, current_revision_id):
        self.current_revision_id = current_revision_id
        super().__init__("The scene changed since it was loaded.")


# ---------------------------------------------------------------- projects

_PROJECT_COLUMNS = """
    p.id, p.public_id, p.owner, p.title, p.description, p.space_type, p.status,
    p.current_revision_id, p.created_at, p.updated_at, p.archived_at
"""


def create_project(conn, owner, title, description, space_type, max_projects):
    count = conn.execute(
        "SELECT COUNT(*) AS n FROM reality_projects WHERE owner = %s AND archived_at IS NULL",
        (owner,),
    ).fetchone()["n"]
    if count >= max_projects:
        raise LimitExceeded(f"You can have at most {max_projects} active Reality projects.")

    project = conn.execute(
        """
        INSERT INTO reality_projects (public_id, owner, title, description, space_type)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id, public_id
        """,
        (new_public_id("prj"), owner, title, description, space_type),
    ).fetchone()

    revision = conn.execute(
        """
        INSERT INTO reality_scene_revisions
            (project_id, owner, revision_number, source, message, scene)
        VALUES (%s, %s, 1, 'initial', 'Original scene', %s)
        RETURNING id
        """,
        (project["id"], owner, Jsonb(scene_ops.new_scene(space_type))),
    ).fetchone()

    conn.execute(
        "UPDATE reality_projects SET current_revision_id = %s WHERE id = %s",
        (revision["id"], project["id"]),
    )
    return get_project(conn, owner, project["public_id"])


def list_projects(conn, owner, include_archived=False):
    return conn.execute(
        f"""
        SELECT {_PROJECT_COLUMNS},
            (SELECT COUNT(*) FROM reality_assets a
              WHERE a.project_id = p.id AND a.deleted_at IS NULL
                AND a.kind IN ('source_image', 'source_video')) AS source_count,
            (SELECT r.revision_number FROM reality_scene_revisions r
              WHERE r.id = p.current_revision_id) AS revision_number
        FROM reality_projects p
        WHERE p.owner = %s AND (%s OR p.archived_at IS NULL)
        ORDER BY p.updated_at DESC
        LIMIT 500
        """,
        (owner, include_archived),
    ).fetchall()


def get_project(conn, owner, public_id, for_update=False):
    lock = " FOR UPDATE" if for_update else ""
    return conn.execute(
        f"SELECT {_PROJECT_COLUMNS} FROM reality_projects p "
        f"WHERE p.public_id = %s AND p.owner = %s{lock}",
        (public_id, owner),
    ).fetchone()


def update_project(conn, project_id, **fields):
    allowed = {"title", "description", "space_type", "status"}
    sets = {k: v for k, v in fields.items() if k in allowed and v is not None}
    if not sets:
        return
    assignments = ", ".join(f"{k} = %s" for k in sets)
    conn.execute(
        f"UPDATE reality_projects SET {assignments}, updated_at = NOW() WHERE id = %s",
        (*sets.values(), project_id),
    )


def archive_project(conn, project_id):
    """Soft archive only; nothing is deleted."""
    conn.execute(
        "UPDATE reality_projects SET status = 'archived', archived_at = NOW(), updated_at = NOW() "
        "WHERE id = %s",
        (project_id,),
    )


def touch_project(conn, project_id):
    conn.execute("UPDATE reality_projects SET updated_at = NOW() WHERE id = %s", (project_id,))


# ------------------------------------------------------------------ assets

_ASSET_COLUMNS = """
    id, public_id, project_id, owner, kind, storage_key, original_name, mime_type,
    file_size, sha256, width, height, duration_seconds, source_job_id, metadata, created_at
"""


def add_asset(conn, project_id, owner, kind, storage_key, mime_type, file_size, sha256,
              original_name=None, width=None, height=None, duration_seconds=None,
              source_job_id=None, metadata=None, public_id=None):
    return conn.execute(
        f"""
        INSERT INTO reality_assets (public_id, project_id, owner, kind, storage_key, original_name,
            mime_type, file_size, sha256, width, height, duration_seconds, source_job_id, metadata)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING {_ASSET_COLUMNS}
        """,
        (public_id or new_public_id("ast"), project_id, owner, kind, storage_key,
         (original_name or "")[:200] or None, mime_type, file_size, sha256, width, height,
         duration_seconds, source_job_id, Jsonb(metadata or {})),
    ).fetchone()


def list_assets(conn, project_id, kinds=None):
    if kinds:
        return conn.execute(
            f"SELECT {_ASSET_COLUMNS} FROM reality_assets WHERE project_id = %s "
            "AND deleted_at IS NULL AND kind = ANY(%s) ORDER BY created_at, id",
            (project_id, list(kinds)),
        ).fetchall()
    return conn.execute(
        f"SELECT {_ASSET_COLUMNS} FROM reality_assets WHERE project_id = %s "
        "AND deleted_at IS NULL ORDER BY created_at, id",
        (project_id,),
    ).fetchall()


def get_asset(conn, owner, public_id):
    return conn.execute(
        f"SELECT {_ASSET_COLUMNS} FROM reality_assets WHERE public_id = %s AND owner = %s "
        "AND deleted_at IS NULL",
        (public_id, owner),
    ).fetchone()


def object_asset_ids(conn, project_id):
    rows = conn.execute(
        "SELECT public_id FROM reality_assets WHERE project_id = %s AND deleted_at IS NULL "
        "AND kind = 'object_model'",
        (project_id,),
    ).fetchall()
    return {r["public_id"] for r in rows}


# -------------------------------------------------------------------- jobs

_JOB_COLUMNS = """
    id, public_id, project_id, owner, job_type, status, stage, progress, provider,
    provider_job_id, input, report, error_code, error_message, attempts, max_attempts,
    cancel_requested, next_poll_at, created_at, started_at, completed_at
"""


def create_job(conn, project_id, owner, job_type, job_input, max_active):
    # Serialize job creation per user so the active-job limit cannot be raced.
    conn.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", ("reality-jobs:" + owner,))
    active = conn.execute(
        "SELECT COUNT(*) AS n FROM reality_jobs WHERE owner = %s AND status = ANY(%s)",
        (owner, list(ACTIVE_JOB_STATES)),
    ).fetchone()["n"]
    if active >= max_active:
        raise LimitExceeded(f"You already have {active} Reality jobs running (limit {max_active}).")
    job = conn.execute(
        f"""
        INSERT INTO reality_jobs (public_id, project_id, owner, job_type, input)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING {_JOB_COLUMNS}
        """,
        (new_public_id("job"), project_id, owner, job_type, Jsonb(job_input)),
    ).fetchone()
    conn.execute(
        "INSERT INTO reality_generation_usage (owner, project_id, job_id, usage_type, units) "
        "VALUES (%s, %s, %s, %s, 1)",
        (owner, project_id, job["id"], job_type),
    )
    conn.execute(
        "UPDATE reality_projects SET status = 'processing', updated_at = NOW() WHERE id = %s",
        (project_id,),
    )
    return job


def get_job(conn, owner, public_id):
    return conn.execute(
        f"SELECT {_JOB_COLUMNS} FROM reality_jobs WHERE public_id = %s AND owner = %s",
        (public_id, owner),
    ).fetchone()


def get_job_by_id(conn, job_id):
    return conn.execute(f"SELECT {_JOB_COLUMNS} FROM reality_jobs WHERE id = %s", (job_id,)).fetchone()


def list_jobs(conn, project_id, limit=50):
    return conn.execute(
        f"SELECT {_JOB_COLUMNS} FROM reality_jobs WHERE project_id = %s "
        "ORDER BY created_at DESC LIMIT %s",
        (project_id, limit),
    ).fetchall()


def request_cancel(conn, job_id):
    """Queued jobs are cancelled immediately; running ones at the next checkpoint."""
    row = conn.execute(
        "UPDATE reality_jobs SET cancel_requested = TRUE WHERE id = %s "
        "AND status = ANY(%s) RETURNING status",
        (job_id, list(ACTIVE_JOB_STATES)),
    ).fetchone()
    if row and row["status"] == "queued":
        finish_job(conn, job_id, "cancelled", error_code="cancelled", error_message="Cancelled by user.")
    return row is not None


def claim_next_job(conn, stale_after_minutes=15):
    """Claim one runnable job. Uses SKIP LOCKED so several workers can run."""
    return conn.execute(
        f"""
        UPDATE reality_jobs SET locked_at = NOW(), attempts = attempts + 1,
            started_at = COALESCE(started_at, NOW())
        WHERE id = (
            SELECT id FROM reality_jobs
            WHERE ((status IN ('queued', 'preprocessing')
                    AND (next_poll_at IS NULL OR next_poll_at <= NOW()))
                   OR (status IN ('submitted', 'processing') AND next_poll_at <= NOW()))
              AND (locked_at IS NULL OR locked_at < NOW() - make_interval(mins => %s))
            ORDER BY COALESCE(next_poll_at, created_at)
            FOR UPDATE SKIP LOCKED
            LIMIT 1
        )
        RETURNING {_JOB_COLUMNS}
        """,
        (stale_after_minutes,),
    ).fetchone()


def update_job(conn, job_id, **fields):
    allowed = {"status", "stage", "progress", "provider", "provider_job_id", "report",
               "error_code", "error_message", "next_poll_at", "locked_at"}
    sets = {k: v for k, v in fields.items() if k in allowed}
    if "report" in sets:
        sets["report"] = Jsonb(sets["report"])
    if not sets:
        return
    assignments = ", ".join(f"{k} = %s" for k in sets)
    conn.execute(f"UPDATE reality_jobs SET {assignments} WHERE id = %s", (*sets.values(), job_id))


def release_lock(conn, job_id):
    conn.execute("UPDATE reality_jobs SET locked_at = NULL WHERE id = %s", (job_id,))


def finish_job(conn, job_id, status, error_code=None, error_message=None, report=None):
    """Move a job to a terminal state and settle its usage reservation atomically."""
    if status not in TERMINAL_JOB_STATES:
        raise ValueError(f"not a terminal status: {status}")
    job = conn.execute(
        """
        UPDATE reality_jobs SET status = %(status)s, error_code = %(code)s,
            error_message = %(message)s,
            progress = CASE WHEN %(status)s = 'succeeded' THEN 100 ELSE progress END,
            report = COALESCE(%(report)s::jsonb, report),
            locked_at = NULL, next_poll_at = NULL, completed_at = NOW()
        WHERE id = %(id)s AND status <> ALL(%(terminal)s)
        RETURNING id, project_id
        """,
        {
            "status": status,
            "code": error_code,
            "message": (error_message or "")[:1000] or None,
            "report": Jsonb(report) if report is not None else None,
            "id": job_id,
            "terminal": list(TERMINAL_JOB_STATES),
        },
    ).fetchone()
    if job is None:
        return False
    conn.execute(
        "UPDATE reality_generation_usage SET status = %s, updated_at = NOW() "
        "WHERE job_id = %s AND status = 'reserved'",
        ("consumed" if status == "succeeded" else "released", job_id),
    )
    still_active = conn.execute(
        "SELECT 1 FROM reality_jobs WHERE project_id = %s AND status = ANY(%s) LIMIT 1",
        (job["project_id"], list(ACTIVE_JOB_STATES)),
    ).fetchone()
    if not still_active:
        conn.execute(
            "UPDATE reality_projects SET status = %s, updated_at = NOW() "
            "WHERE id = %s AND status <> 'archived'",
            ("ready" if status == "succeeded" else "draft", job["project_id"]),
        )
    return True


# --------------------------------------------------------------- revisions

_REV_COLUMNS = """
    id, project_id, revision_number, parent_revision_id, source, message, operations,
    scene, created_at
"""


def get_revision(conn, project_id, revision_id):
    return conn.execute(
        f"SELECT {_REV_COLUMNS} FROM reality_scene_revisions WHERE id = %s AND project_id = %s",
        (revision_id, project_id),
    ).fetchone()


def current_revision(conn, project):
    return get_revision(conn, project["id"], project["current_revision_id"])


def list_revisions(conn, project_id, limit=100):
    return conn.execute(
        """
        SELECT id, revision_number, parent_revision_id, source, message,
               jsonb_array_length(operations) AS operation_count, created_at
        FROM reality_scene_revisions WHERE project_id = %s
        ORDER BY revision_number DESC LIMIT %s
        """,
        (project_id, limit),
    ).fetchall()


def commit_revision(conn, owner, project_public_id, base_revision_id, operations, source,
                    message, context=None, allowed=None, environment=None):
    """Apply operations on top of the current revision and append a new one.

    Locks the project row, so concurrent editors (browser + Unity) cannot
    lose each other's work: a stale base_revision_id raises RevisionConflict.
    Pass base_revision_id=None only for trusted server-side commits.
    """
    project = get_project(conn, owner, project_public_id, for_update=True)
    if project is None:
        return None, None
    if base_revision_id is not None and base_revision_id != project["current_revision_id"]:
        raise RevisionConflict(project["current_revision_id"])
    base = current_revision(conn, project)
    if environment is not None:
        new_scene = scene_ops.set_environment(base["scene"], **environment)
        results = []
        if operations:
            new_scene, results = scene_ops.apply_operations(new_scene, operations, context, allowed)
    else:
        new_scene, results = scene_ops.apply_operations(base["scene"], operations, context, allowed)
    number = conn.execute(
        "SELECT COALESCE(MAX(revision_number), 0) + 1 AS n FROM reality_scene_revisions "
        "WHERE project_id = %s",
        (project["id"],),
    ).fetchone()["n"]
    revision = conn.execute(
        f"""
        INSERT INTO reality_scene_revisions (project_id, owner, revision_number,
            parent_revision_id, source, message, operations, scene)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING {_REV_COLUMNS}
        """,
        (project["id"], owner, number, base["id"], source, (message or "")[:300],
         Jsonb(operations or []), Jsonb(new_scene)),
    ).fetchone()
    conn.execute(
        "UPDATE reality_projects SET current_revision_id = %s, updated_at = NOW() WHERE id = %s",
        (revision["id"], project["id"]),
    )
    return revision, results


def move_pointer(conn, owner, project_public_id, direction, base_revision_id=None):
    """Undo (to parent) or redo (to the newest child). Never deletes revisions."""
    project = get_project(conn, owner, project_public_id, for_update=True)
    if project is None:
        return None
    if base_revision_id is not None and base_revision_id != project["current_revision_id"]:
        raise RevisionConflict(project["current_revision_id"])
    current = current_revision(conn, project)
    if direction == "undo":
        target_id = current["parent_revision_id"]
    else:
        child = conn.execute(
            "SELECT id FROM reality_scene_revisions WHERE parent_revision_id = %s "
            "ORDER BY id DESC LIMIT 1",
            (current["id"],),
        ).fetchone()
        target_id = child["id"] if child else None
    if target_id is None:
        return current, False
    conn.execute(
        "UPDATE reality_projects SET current_revision_id = %s, updated_at = NOW() WHERE id = %s",
        (target_id, project["id"]),
    )
    return get_revision(conn, project["id"], target_id), True


def can_redo(conn, revision_id):
    return conn.execute(
        "SELECT 1 FROM reality_scene_revisions WHERE parent_revision_id = %s LIMIT 1",
        (revision_id,),
    ).fetchone() is not None
