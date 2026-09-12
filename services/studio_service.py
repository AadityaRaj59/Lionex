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

    Jobs are created with status "queued".
    The MyStudio background worker later claims
    and processes them.
    """

    # =====================================================
    # USER VALIDATION
    # =====================================================

    if not user:

        raise ValueError(
            "User is required."
        )


    # =====================================================
    # GENERATION TYPE
    # =====================================================

    generation_type = (
        str(
            generation_type
            or ""
        )
        .strip()
        .lower()
    )

    if (
        generation_type
        not in ALLOWED_GENERATION_TYPES
    ):

        raise ValueError(
            f"Unsupported generation type: "
            f"{generation_type}"
        )


    # =====================================================
    # PROMPT
    # =====================================================

    prompt = (
        str(
            prompt
            or ""
        )
        .strip()
    )

    if not prompt:

        raise ValueError(
            "Prompt is required."
        )


    # =====================================================
    # MODEL
    # =====================================================

    if model:

        model = (
            str(model)
            .strip()
        )

    else:

        model = "auto"


    # =====================================================
    # NEGATIVE PROMPT
    # =====================================================

    if negative_prompt:

        negative_prompt = (
            str(negative_prompt)
            .strip()
        )

        if not negative_prompt:

            negative_prompt = None

    else:

        negative_prompt = None


    # =====================================================
    # RESOLUTION
    # =====================================================

    resolution = (
        str(
            resolution
            or "1K"
        )
        .strip()
        .upper()
    )


    # =====================================================
    # ASPECT RATIO
    # =====================================================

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
                provider,
                provider_job_id
            )

            VALUES (
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s
            )
            RETURNING id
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
                None,
                None
            )
        )

        job_id = cursor.fetchone()["id"]

        conn.commit()


        # =================================================
        # CREATED JOB RESPONSE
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

            "error_message":
                None,

            "provider":
                None,

            "provider_job_id":
                None,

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
    Get a MyStudio generation job belonging to
    the authenticated Lionex user.

    If generation has produced an output,
    the latest studio_outputs row is included
    under the "output" key.
    """

    if not user:

        return None


    # =====================================================
    # DATABASE
    # =====================================================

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

            WHERE id = %s

            AND user = %s

            LIMIT 1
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
        # FETCH LATEST GENERATED OUTPUT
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

            WHERE job_id = %s

            ORDER BY id DESC

            LIMIT 1
            """,
            (
                job_id,
            )
        ).fetchone()


        # =================================================
        # ATTACH OUTPUT
        # =================================================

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


# =========================================================
# GET LATEST USER GENERATIONS
# =========================================================

def get_user_generation_jobs(
    user,
    generation_type=None,
    limit=50
):
    """
    Fetch recent MyStudio generation jobs
    belonging to a user.

    Useful later for:
        - generation history
        - MyStudio library
        - recent generations
    """

    if not user:

        return []


    # =====================================================
    # SAFE LIMIT
    # =====================================================

    try:

        limit = int(
            limit
        )

    except (
        TypeError,
        ValueError
    ):

        limit = 50


    limit = max(
        1,
        min(
            limit,
            100
        )
    )


    # =====================================================
    # DATABASE
    # =====================================================

    conn = db()

    try:

        if generation_type:

            generation_type = (
                str(
                    generation_type
                )
                .strip()
                .lower()
            )

            rows = conn.execute(
                """
                SELECT

                    id,

                    user,

                    type,

                    model,

                    prompt,

                    resolution,

                    aspect_ratio,

                    status,

                    progress,

                    credits_used,

                    provider,

                    error_message,

                    created_at,

                    completed_at

                FROM studio_jobs

                WHERE user = %s

                AND type = %s

                ORDER BY id DESC

                LIMIT %s
                """,
                (
                    user,
                    generation_type,
                    limit
                )
            ).fetchall()

        else:

            rows = conn.execute(
                """
                SELECT

                    id,

                    user,

                    type,

                    model,

                    prompt,

                    resolution,

                    aspect_ratio,

                    status,

                    progress,

                    credits_used,

                    provider,

                    error_message,

                    created_at,

                    completed_at

                FROM studio_jobs

                WHERE user = %s

                ORDER BY id DESC

                LIMIT %s
                """,
                (
                    user,
                    limit
                )
            ).fetchall()


        return [

            dict(row)

            for row in rows

        ]


    finally:

        conn.close()
