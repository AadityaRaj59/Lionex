from utils.database import db


# =========================================================
# LIONEX MYSTUDIO — JOB SERVICE
# =========================================================

ALLOWED_GENERATION_TYPES = {
    "image",
    "video",
    "image_to_video",
    "effect"
}


# =========================================================
# CREATE GENERATION JOB
# =========================================================

def create_generation_job(
    user,
    generation_type,
    prompt,
    model=None,
    negative_prompt=None,
    resolution="1K",
    aspect_ratio="1:1"
):
    """
    Create a new MyStudio generation job.

    The worker will later claim this queued job
    and route it to the correct generation provider.
    """

    # =====================================================
    # VALIDATION
    # =====================================================

    if not user:

        raise ValueError(
            "User is required."
        )

    generation_type = (
        str(generation_type)
        .strip()
        .lower()
    )

    if generation_type not in ALLOWED_GENERATION_TYPES:

        raise ValueError(
            f"Unsupported generation type: "
            f"{generation_type}"
        )

    if not prompt or not str(prompt).strip():

        raise ValueError(
            "Prompt is required."
        )

    prompt = (
        str(prompt)
        .strip()
    )


    # =====================================================
    # OPTIONAL VALUES
    # =====================================================

    if model:

        model = (
            str(model)
            .strip()
        )

    else:

        model = "auto"


    if negative_prompt:

        negative_prompt = (
            str(negative_prompt)
            .strip()
        )

    else:

        negative_prompt = None


    resolution = (
        str(
            resolution
            or "1K"
        )
        .strip()
        .upper()
    )


    aspect_ratio = (
        str(
            aspect_ratio
            or "1:1"
        )
        .strip()
    )


    # =====================================================
    # DATABASE
    # =====================================================

    conn = db()

    try:

        cursor = conn.execute(
            """
            INSERT INTO studio_jobs
            (
                user,
                type,
                model,
                prompt,
                negative_prompt,
                resolution,
                aspect_ratio,
                status,
                progress,
                credits_used,
                error_message,
                provider
            )

            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user,
                generation_type,
                model,
                prompt,
                negative_prompt,
                resolution,
                aspect_ratio,
                "queued",
                0,
                0,
                None,
                None
            )
        )

        job_id = cursor.lastrowid

        conn.commit()


        # =================================================
        # RESPONSE
        # =================================================

        return {

            "id":
                job_id,

            "user":
                user,

            "type":
                generation_type,

            "model":
                model,

            "prompt":
                prompt,

            "negative_prompt":
                negative_prompt,

            "resolution":
                resolution,

            "aspect_ratio":
                aspect_ratio,

            "status":
                "queued",

            "progress":
                0,

            "credits_used":
                0,

            "output":
                None

        }


    except Exception:

        conn.rollback()

        raise


    finally:

        conn.close()


# =========================================================
# GET GENERATION JOB
# =========================================================

def get_generation_job(
    job_id,
    user
):
    """
    Get a MyStudio job belonging to the logged-in user.

    If generation has produced an output, the newest
    studio_outputs record is included under `output`.
    """

    conn = db()

    try:

        # =================================================
        # FETCH JOB
        # =================================================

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
                aspect_ratio,

                status,
                progress,

                credits_used,

                error_message,
                provider,
                provider_job_id,

                created_at,
                completed_at

            FROM studio_jobs

            WHERE id = ?
            AND user = ?
            """,
            (
                job_id,
                user
            )
        ).fetchone()


        if not job:

            return None


        result = dict(
            job
        )


        # =================================================
        # FETCH GENERATED OUTPUT
        # =================================================

        output = conn.execute(
            """
            SELECT

                id,
                job_id,

                output_type,

                file_url,
                thumbnail_url,

                width,
                height,

                duration,
                file_size,

                created_at

            FROM studio_outputs

            WHERE job_id = ?

            ORDER BY id DESC

            LIMIT 1
            """,
            (
                job_id,
            )
        ).fetchone()


        if output:

            result[
                "output"
            ] = dict(
                output
            )

        else:

            result[
                "output"
            ] = None


        return result


    finally:

        conn.close()
