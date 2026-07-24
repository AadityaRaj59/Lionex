# =========================================================
# LIONEX MYSTUDIO — PAYMENT & CREDIT SERVICE
# =========================================================

import secrets

from utils.database import db


# =========================================================
# SERVER-SIDE CREDIT PACKAGES
# =========================================================

CREDIT_PACKAGES = {

    "starter": {
        "name": "Starter",
        "amount_paise": 9900,
        "credits": 100
    },

    "creator": {
        "name": "Creator",
        "amount_paise": 29900,
        "credits": 350
    },

    "pro": {
        "name": "Pro",
        "amount_paise": 99900,
        "credits": 1300
    }

}


# =========================================================
# GENERATE ORDER CODE
# =========================================================

def generate_order_code():
    """
    Generate a public Lionex payment order code.

    Example:
        LNX-8F29A1C4
    """

    return (
        "LNX-"
        + secrets.token_hex(4).upper()
    )


# =========================================================
# GET / CREATE USER WALLET
# =========================================================

def get_or_create_wallet(
    user
):

    if not user:

        raise ValueError(
            "User is required."
        )

    conn = db()

    try:

        conn.execute(
            """
            INSERT OR IGNORE INTO studio_credit_wallets
            (
                user,
                balance,
                lifetime_purchased,
                lifetime_used
            )

            VALUES (?, 0, 0, 0)
            """,
            (
                user,
            )
        )

        conn.commit()

        wallet = conn.execute(
            """
            SELECT

                id,
                user,
                balance,
                lifetime_purchased,
                lifetime_used,
                created_at,
                updated_at

            FROM studio_credit_wallets

            WHERE user = ?
            """,
            (
                user,
            )
        ).fetchone()

        if not wallet:

            raise RuntimeError(
                "Unable to create credit wallet."
            )

        return dict(
            wallet
        )

    finally:

        conn.close()


# =========================================================
# CREATE PAYMENT ORDER
# =========================================================

def create_payment_order(
    user,
    package_code
):
    """
    Create a payment order using server-controlled
    package pricing.

    Client-provided amount and credit values are never
    trusted.
    """

    if not user:

        raise ValueError(
            "User is required."
        )

    package_code = (
        str(
            package_code
            or ""
        )
        .strip()
        .lower()
    )

    package = CREDIT_PACKAGES.get(
        package_code
    )

    if not package:

        raise ValueError(
            "Invalid credit package."
        )

    conn = db()

    try:

        # Make sure the user exists.

        existing_user = conn.execute(
            """
            SELECT username

            FROM users

            WHERE username = ?
            LIMIT 1
            """,
            (
                user,
            )
        ).fetchone()

        if not existing_user:

            raise ValueError(
                "User does not exist."
            )

        # Generate a collision-safe public order code.

        order_code = None

        for _ in range(10):

            candidate = (
                generate_order_code()
            )

            exists = conn.execute(
                """
                SELECT id

                FROM studio_payment_orders

                WHERE order_code = ?
                """,
                (
                    candidate,
                )
            ).fetchone()

            if not exists:

                order_code = candidate

                break

        if not order_code:

            raise RuntimeError(
                "Unable to generate unique order code."
            )

        cursor = conn.execute(
            """
            INSERT INTO studio_payment_orders
            (
                order_code,
                user,
                package_code,
                amount_paise,
                credits,
                status
            )

            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                order_code,
                user,
                package_code,
                package["amount_paise"],
                package["credits"],
                "created"
            )
        )

        order_id = cursor.lastrowid

        conn.commit()

        return {

            "id":
                order_id,

            "order_code":
                order_code,

            "user":
                user,

            "package_code":
                package_code,

            "package_name":
                package["name"],

            "amount_paise":
                package["amount_paise"],

            "amount_rupees":
                package["amount_paise"] // 100,

            "credits":
                package["credits"],

            "status":
                "created"

        }

    except Exception:

        conn.rollback()

        raise

    finally:

        conn.close()


# =========================================================
# GET PAYMENT ORDER
# =========================================================

def get_payment_order(
    order_code,
    user
):

    conn = db()

    try:

        order = conn.execute(
            """
            SELECT

                id,
                order_code,
                user,
                package_code,
                amount_paise,
                credits,
                utr,
                status,
                created_at,
                submitted_at,
                verified_at,
                verified_by,
                rejection_reason

            FROM studio_payment_orders

            WHERE order_code = ?
            AND user = ?

            LIMIT 1
            """,
            (
                order_code,
                user
            )
        ).fetchone()

        if not order:

            return None

        return dict(
            order
        )

    finally:

        conn.close()
