# =========================================================
# LIONEX MYSTUDIO — PAYMENT & CREDIT SERVICE
# =========================================================

import re
import secrets
import sqlite3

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
# NORMALIZE UTR / TRANSACTION REFERENCE
# =========================================================

def normalize_utr(
    utr
):
    """
    Normalize a submitted UPI transaction reference.

    Different UPI/bank apps can expose references in
    different formats, so we accept letters and numbers
    rather than assuming every reference is exactly
    12 numeric digits.

    Spaces and common separators are removed.
    """

    utr = (
        str(
            utr
            or ""
        )
        .strip()
        .upper()
    )

    utr = re.sub(
        r"[\s\-_]+",
        "",
        utr
    )

    return utr


# =========================================================
# VALIDATE UTR / TRANSACTION REFERENCE
# =========================================================

def validate_utr(
    utr
):
    """
    Validate a payment reference conservatively.

    This validation only checks whether the reference is
    structurally acceptable for manual verification.

    It does NOT prove that payment was received.
    """

    utr = normalize_utr(
        utr
    )

    if not utr:

        raise ValueError(
            "Transaction reference is required."
        )

    if len(utr) < 6:

        raise ValueError(
            "Transaction reference is too short."
        )

    if len(utr) > 40:

        raise ValueError(
            "Transaction reference is too long."
        )

    if not re.fullmatch(
        r"[A-Z0-9]+",
        utr
    ):

        raise ValueError(
            "Transaction reference contains invalid characters."
        )

    return utr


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

        # =================================================
        # VERIFY USER EXISTS
        # =================================================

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


        # =================================================
        # GENERATE UNIQUE ORDER CODE
        # =================================================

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


        # =================================================
        # CREATE ORDER
        # =================================================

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

    if not order_code:

        return None

    if not user:

        return None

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


# =========================================================
# SUBMIT PAYMENT FOR VERIFICATION
# =========================================================

def submit_payment_for_verification(
    user,
    order_code,
    utr
):
    """
    Submit a payment order for manual verification.

    Security rules:

        - User must own the order.
        - Order must still be in "created" state.
        - UTR/reference must be structurally valid.
        - UTR/reference must not already be used.
        - No credits are granted here.

    Successful transition:

        created
            ↓
        pending
    """

    if not user:

        raise ValueError(
            "User is required."
        )

    order_code = (
        str(
            order_code
            or ""
        )
        .strip()
        .upper()
    )

    if not order_code:

        raise ValueError(
            "Order ID is required."
        )

    utr = validate_utr(
        utr
    )

    conn = db()

    try:

        # =================================================
        # BEGIN WRITE TRANSACTION
        # =================================================

        conn.execute(
            "BEGIN IMMEDIATE"
        )


        # =================================================
        # FETCH ORDER OWNED BY CURRENT USER
        # =================================================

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
                status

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

            raise ValueError(
                "Payment order was not found."
            )


        # =================================================
        # ORDER STATE VALIDATION
        # =================================================

        if order["status"] != "created":

            if (
                order["status"] == "pending"
                and order["utr"] == utr
            ):

                # Idempotent retry:
                # browser/network may have repeated the
                # exact same successful request.

                conn.commit()

                return {

                    "id":
                        order["id"],

                    "order_code":
                        order["order_code"],

                    "package_code":
                        order["package_code"],

                    "amount_paise":
                        order["amount_paise"],

                    "amount_rupees":
                        order["amount_paise"] // 100,

                    "credits":
                        order["credits"],

                    "utr":
                        order["utr"],

                    "status":
                        "pending"

                }


            raise ValueError(
                "This payment order has already been submitted or closed."
            )


        # =================================================
        # CHECK DUPLICATE TRANSACTION REFERENCE
        # =================================================

        duplicate = conn.execute(
            """
            SELECT

                id,
                order_code

            FROM studio_payment_orders

            WHERE utr = ?
            AND id != ?

            LIMIT 1
            """,
            (
                utr,
                order["id"]
            )
        ).fetchone()


        if duplicate:

            raise ValueError(
                "This transaction reference has already been submitted."
            )


        # =================================================
        # MOVE ORDER TO PENDING
        # =================================================

        cursor = conn.execute(
            """
            UPDATE studio_payment_orders

            SET

                utr = ?,

                status = 'pending',

                submitted_at = CURRENT_TIMESTAMP,

                rejection_reason = NULL

            WHERE id = ?
            AND user = ?
            AND status = 'created'
            """,
            (
                utr,
                order["id"],
                user
            )
        )


        if cursor.rowcount != 1:

            raise RuntimeError(
                "Payment order could not be submitted."
            )


        conn.commit()


        # =================================================
        # RETURN PENDING ORDER
        # =================================================

        return {

            "id":
                order["id"],

            "order_code":
                order["order_code"],

            "package_code":
                order["package_code"],

            "amount_paise":
                order["amount_paise"],

            "amount_rupees":
                order["amount_paise"] // 100,

            "credits":
                order["credits"],

            "utr":
                utr,

            "status":
                "pending"

        }


    except sqlite3.IntegrityError as error:

        conn.rollback()

        # UNIQUE(utr) is the final database-level
        # protection against duplicate references.

        if (
            "utr" in str(error).lower()
        ):

            raise ValueError(
                "This transaction reference has already been submitted."
            )

        raise


    except Exception:

        conn.rollback()

        raise


    finally:

        conn.close()
