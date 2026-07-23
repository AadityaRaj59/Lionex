from utils.database import db


# =====================================================
# STUDIO SERVICE
# =====================================================

ALLOWED_GENERATION_TYPES = {
    "image",
    "video",
    "image_to_video",
    "effect"
}


# =====================================================
# CREATE GENERATION JOB
# =====================================================

def create_generation_job(
    user,
    generation_type,
    prompt,
    model=None,
    negative_prompt=None
):
    """
    Create a new MyStudio generation job.
    """

    # ==========================================
    # VALIDATION
    # ==========================================

    if not user:
        raise ValueError("User is required.")

    if generation_type not in ALLOWED_GENERATION_TYPES:
        raise ValueError(
            f"Unsupported generation type: {generation_type}"
        )

    if not prompt or not prompt.strip():
        raise ValueError("Prompt is required.")

    prompt = prompt.strip()

    if negative_prompt:
        negative_prompt = negative_prompt.strip()

    # ==========================================
    # DATABASE
    # ==========================================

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
                status,
                progress,
                credits_used
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user,
                generation_type,
                model,
                prompt,
                negative_prompt,
                "queued",
                0,
                0
            )
        )

        job_id = cursor.lastrowid

        conn.commit()

        return {
            "id": job_id,
            "user": user,
            "type": generation_type,
            "model": model,
            "prompt": prompt,
            "status": "queued",
            "progress": 0,
            "credits_used": 0
        }

    except Exception:

        conn.rollback()
        raise

    finally:

        conn.close()


# =====================================================
# GET GENERATION JOB
# =====================================================

def get_generation_job(job_id, user):
    """
    Get a Studio job belonging to the logged-in user.
    """

    conn = db()

    try:

        job = conn.execute(
            """
            SELECT
                id,
                user,
                type,
                model,
                prompt,
                negative_prompt,
                status,
                progress,
                credits_used,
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

        return dict(job)

    finally:

        conn.close()
