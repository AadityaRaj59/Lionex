# =========================================================
# LIONEX MYSTUDIO — GENERATION WORKER
# =========================================================

import time
import os

from utils.database import db

from services.image_generation_service import (
    generate_image
)


# =========================================================
# CONFIG
# =========================================================

WORKER_SLEEP_SECONDS = 1


# =========================================================
# CLAIM NEXT QUEUED JOB
# =========================================================

def claim_next_job():
    """
    Atomically claim one queued MyStudio job.

    Returns:
        dict -> claimed job
        None -> no queued jobs
    """

    conn = db()

    try:

        # Start an immediate transaction so another worker
        # cannot claim the same queued job simultaneously.

        conn.execute(
            "BEGIN IMMEDIATE"
        )

        job = conn.execute(
            """
            SELECT
                id,
                user,
                type,
                model,
                prompt,
                negative_prompt,
                resolution,
                aspect_ratio

            FROM studio_jobs

            WHERE status = 'queued'

            ORDER BY
                created_at ASC,
                id ASC

            LIMIT 1
            """
        ).fetchone()

        if not job:

            conn.commit()

            return None

        job_id = job["id"]

        cursor = conn.execute(
            """
            UPDATE studio_jobs

            SET
                status = 'processing',
                progress = 10,
                error_message = NULL

            WHERE id = ?
            AND status = 'queued'
            """,
            (
                job_id,
            )
        )

        # Safety check.
        # If no row changed, another worker got it first.

        if cursor.rowcount != 1:

            conn.rollback()

            return None

        conn.commit()

        return dict(job)

    except Exception:

        conn.rollback()

        raise

    finally:

        conn.close()


# =========================================================
# UPDATE PROGRESS
# =========================================================

def update_job_progress(
    job_id,
    progress
):

    progress = max(
        0,
        min(
            int(progress),
            99
        )
    )

    conn = db()

    try:

        conn.execute(
            """
            UPDATE studio_jobs

            SET progress = ?

            WHERE id = ?
            AND status = 'processing'
            """,
            (
                progress,
                job_id
            )
        )

        conn.commit()

    finally:

        conn.close()


# =========================================================
# COMPLETE IMAGE JOB
# =========================================================

def complete_image_job(
    job_id,
    result
):
    """
    Save generated image metadata and mark job completed.
    """

    conn = db()

    try:

        conn.execute(
            "BEGIN"
        )

        output_path = result.get(
            "output_path"
        )

        file_size = None

        if (
            output_path
            and os.path.exists(output_path)
        ):

            file_size = os.path.getsize(
                output_path
            )

        # -----------------------------------------
        # Save generated asset
        # -----------------------------------------

        cursor = conn.execute(
            """
            INSERT INTO studio_outputs
            (
                job_id,
                output_type,
                file_url,
                thumbnail_url,
                width,
                height,
                duration,
                file_size
            )

            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                job_id,
                "image",
                result.get("output_url"),
                result.get("output_url"),
                None,
                None,
                None,
                file_size
            )
        )

        output_id = cursor.lastrowid

        # -----------------------------------------
        # Complete job
        # -----------------------------------------

        conn.execute(
            """
            UPDATE studio_jobs

            SET
                status = 'completed',
                progress = 100,
                provider = ?,
                model = ?,
                completed_at = CURRENT_TIMESTAMP,
                error_message = NULL

            WHERE id = ?
            """,
            (
                result.get("provider"),
                result.get("model"),
                job_id
            )
        )

        conn.commit()

        print(
            f"✅ MyStudio job {job_id} completed "
            f"(output {output_id})."
        )

    except Exception:

        conn.rollback()

        raise

    finally:

        conn.close()


# =========================================================
# FAIL JOB
# =========================================================

def fail_job(
    job_id,
    error
):

    # Never expose arbitrary provider internals directly
    # to the frontend. Store a bounded message for debugging.

    error_message = str(error)

    if len(error_message) > 1000:

        error_message = (
            error_message[:1000]
        )

    conn = db()

    try:

        conn.execute(
            """
            UPDATE studio_jobs

            SET
                status = 'failed',
                progress = 0,
                error_message = ?,
                completed_at = CURRENT_TIMESTAMP

            WHERE id = ?
            """,
            (
                error_message,
                job_id
            )
        )

        conn.commit()

    finally:

        conn.close()

    print(
        f"❌ MyStudio job {job_id} failed:",
        error_message
    )


# =========================================================
# PROCESS IMAGE JOB
# =========================================================

def process_image_job(
    job
):

    job_id = job["id"]

    update_job_progress(
        job_id,
        20
    )

    result = generate_image(

        prompt=
            job["prompt"],

        negative_prompt=
            job.get("negative_prompt"),

        model=
            job.get("model")
            or "auto",

        resolution=
            job.get("resolution")
            or "1K",

        aspect_ratio=
            job.get("aspect_ratio")
            or "1:1"

    )

    update_job_progress(
        job_id,
        90
    )

    complete_image_job(
        job_id=job_id,
        result=result
    )


# =========================================================
# PROCESS JOB
# =========================================================

def process_job(
    job
):

    generation_type = (
        job.get("type")
        or ""
    ).strip().lower()

    if generation_type == "image":

        process_image_job(
            job
        )

        return

    # Video support will be routed here later
    # through Runway.

    if generation_type in {
        "video",
        "image_to_video",
        "effect"
    }:

        raise RuntimeError(
            f"{generation_type} generation "
            "is not connected yet."
        )

    raise RuntimeError(
        f"Unsupported generation type: "
        f"{generation_type}"
    )


# =========================================================
# MAIN WORKER LOOP
# =========================================================

def studio_generation_worker():
    """
    Continuously process queued MyStudio jobs.

    Designed to run as a daemon thread.
    """

    print(
        "🎨 MyStudio generation worker started."
    )

    while True:

        job = None

        try:

            job = claim_next_job()

            if not job:

                time.sleep(
                    WORKER_SLEEP_SECONDS
                )

                continue

            print(
                f"🎨 Processing MyStudio job "
                f"{job['id']} "
                f"({job['type']})"
            )

            process_job(
                job
            )

        except Exception as error:

            if job:

                try:

                    fail_job(
                        job["id"],
                        error
                    )

                except Exception as fail_error:

                    print(
                        "MYSTUDIO FAILURE UPDATE ERROR:",
                        fail_error
                    )

            else:

                print(
                    "MYSTUDIO WORKER ERROR:",
                    error
                )

                time.sleep(
                    WORKER_SLEEP_SECONDS
                )
