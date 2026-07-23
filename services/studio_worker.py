# =========================================================
# LIONEX MYSTUDIO — GENERATION WORKER
# =========================================================

import os
import time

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
    Atomically claim one queued MyStudio generation job.

    Returns:
        dict -> claimed job
        None -> no queued jobs available
    """

    conn = db()

    try:

        # Prevent multiple workers from claiming
        # the same queued job.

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


        # -------------------------------------------------
        # No queued jobs
        # -------------------------------------------------

        if not job:

            conn.commit()

            return None


        job_id = job["id"]


        # -------------------------------------------------
        # Claim job
        # -------------------------------------------------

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


        # -------------------------------------------------
        # Safety check
        # -------------------------------------------------

        if cursor.rowcount != 1:

            conn.rollback()

            return None


        conn.commit()

        return dict(
            job
        )


    except Exception:

        conn.rollback()

        raise


    finally:

        conn.close()


# =========================================================
# UPDATE JOB PROGRESS
# =========================================================

def update_job_progress(
    job_id,
    progress
):
    """
    Update progress for a currently processing job.

    Progress is intentionally capped at 99 here.
    Completion sets it to 100 separately.
    """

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
    Store generated image metadata in studio_outputs
    and mark the MyStudio job as completed.
    """

    conn = db()

    try:

        conn.execute(
            "BEGIN"
        )


        # =================================================
        # FILE INFORMATION
        # =================================================

        output_path = result.get(
            "output_path"
        )

        output_url = result.get(
            "output_url"
        )

        file_size = None


        if (
            output_path
            and os.path.exists(
                output_path
            )
        ):

            file_size = os.path.getsize(
                output_path
            )


        # =================================================
        # VALIDATE RESULT
        # =================================================

        if not output_url:

            raise RuntimeError(
                "Image generation completed "
                "without an output URL."
            )


        # =================================================
        # SAVE GENERATED OUTPUT
        # =================================================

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

            VALUES (
                ?,
                ?,
                ?,
                ?,
                ?,
                ?,
                ?,
                ?
            )
            """,
            (
                job_id,

                "image",

                output_url,

                output_url,

                result.get(
                    "width"
                ),

                result.get(
                    "height"
                ),

                None,

                file_size
            )
        )


        output_id = (
            cursor.lastrowid
        )


        # =================================================
        # COMPLETE JOB
        # =================================================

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
                result.get(
                    "provider"
                ),

                result.get(
                    "model"
                ),

                job_id
            )
        )


        conn.commit()


        print(
            f"✅ MyStudio job "
            f"{job_id} completed "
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
    """
    Mark a generation job as failed and save
    a bounded error message for debugging.
    """

    error_message = str(
        error
    )


    # Prevent huge provider responses from being
    # dumped into the database.

    if len(
        error_message
    ) > 1000:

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
        f"❌ MyStudio job "
        f"{job_id} failed:",
        error_message
    )


# =========================================================
# PROCESS IMAGE JOB
# =========================================================

def process_image_job(
    job
):
    """
    Process a MyStudio image generation job.

    The authenticated job owner is passed to the image
    service so the result is stored under:

        static/uploads/<user>/gen_photo/
    """

    job_id = job[
        "id"
    ]


    # =====================================================
    # INITIAL PROCESSING PROGRESS
    # =====================================================

    update_job_progress(
        job_id,
        20
    )


    # =====================================================
    # GENERATE IMAGE
    # =====================================================

    result = generate_image(

        # CRITICAL:
        # Required for per-user generation storage.
        user=
            job["user"],

        prompt=
            job["prompt"],

        negative_prompt=
            job.get(
                "negative_prompt"
            ),

        model=
            job.get(
                "model"
            )
            or "auto",

        resolution=
            job.get(
                "resolution"
            )
            or "1K",

        aspect_ratio=
            job.get(
                "aspect_ratio"
            )
            or "1:1"

    )


    # =====================================================
    # GENERATION FINISHED
    # =====================================================

    update_job_progress(
        job_id,
        90
    )


    # =====================================================
    # SAVE OUTPUT + COMPLETE
    # =====================================================

    complete_image_job(

        job_id=
            job_id,

        result=
            result

    )


# =========================================================
# PROCESS JOB
# =========================================================

def process_job(
    job
):
    """
    Route a claimed MyStudio job to the correct
    generation processor.
    """

    generation_type = (
        job.get(
            "type"
        )
        or ""
    )

    generation_type = (
        generation_type
        .strip()
        .lower()
    )


    # =====================================================
    # IMAGE GENERATION
    # =====================================================

    if generation_type == "image":

        process_image_job(
            job
        )

        return


    # =====================================================
    # VIDEO GENERATION
    # =====================================================

    # Video generation will later be routed to the
    # video provider and stored in:
    #
    # static/uploads/<user>/gen_video/

    if generation_type in {

        "video",

        "image_to_video",

        "effect"

    }:

        raise RuntimeError(
            f"{generation_type} generation "
            "is not connected yet."
        )


    # =====================================================
    # UNKNOWN TYPE
    # =====================================================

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

    Designed to run as a daemon thread from run.py.
    """

    print(
        "🎨 MyStudio generation worker started."
    )


    while True:

        job = None


        try:

            # =============================================
            # CLAIM NEXT JOB
            # =============================================

            job = claim_next_job()


            # =============================================
            # NOTHING QUEUED
            # =============================================

            if not job:

                time.sleep(
                    WORKER_SLEEP_SECONDS
                )

                continue


            # =============================================
            # PROCESS CLAIMED JOB
            # =============================================

            print(
                f"🎨 Processing MyStudio job "
                f"{job['id']} "
                f"({job['type']}) "
                f"for user {job['user']}"
            )


            process_job(
                job
            )


        except Exception as error:

            # =============================================
            # JOB-SPECIFIC FAILURE
            # =============================================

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


            # =============================================
            # GENERAL WORKER FAILURE
            # =============================================

            else:

                print(
                    "MYSTUDIO WORKER ERROR:",
                    error
                )

                time.sleep(
                    WORKER_SLEEP_SECONDS
                )
