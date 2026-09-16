# =========================================================
# LIONEX ROOT — PAYMENT MANAGEMENT
# =========================================================

from flask import (
    render_template,
    request,
    jsonify,
    session
)

from utils.database import db
from root.auth import require_root

# =========================================================
# REGISTER PAYMENT ROUTES
# =========================================================

def register_payment_routes(
    root_bp
):

    # =====================================================
    # PAYMENT DASHBOARD
    # =====================================================

    @root_bp.route(
        "/root/payments"
    )
    @require_root
    def root_payments():

        conn = db()

        try:

            # =============================================
            # PENDING PAYMENTS
            # =============================================

            pending_payments = conn.execute(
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
                    submitted_at

                FROM studio_payment_orders

                WHERE status = 'pending'

                ORDER BY
                    submitted_at ASC,
                    id ASC
                """
            ).fetchall()


            # =============================================
            # RECENT PROCESSED PAYMENTS
            # =============================================

            processed_payments = conn.execute(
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

                WHERE status IN (
                    'approved',
                    'rejected'
                )

                ORDER BY
                    verified_at DESC,
                    id DESC

                LIMIT 100
                """
            ).fetchall()


            return render_template(

                "root/payments.html",

                pending_payments=[
                    dict(row)
                    for row
                    in pending_payments
                ],

                processed_payments=[
                    dict(row)
                    for row
                    in processed_payments
                ]

            )


        finally:

            conn.close()


    # =====================================================
    # APPROVE PAYMENT
    # =====================================================

    @root_bp.route(
        "/root/api/payments/<order_code>/approve",
        methods=["POST"]
    )
    def root_approve_payment(order_code):

        admin_user = session.get(
            "user"
        )

        if not admin_user:

            return jsonify({

                "success": False,

                "error":
                    "Unauthorized."

            }), 401


        conn = db()

        try:

            # =============================================
            # LOCK DATABASE FOR ATOMIC APPROVAL
            # =============================================

            # =============================================
            # FETCH PAYMENT ORDER
            # =============================================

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

                WHERE order_code = %s

                LIMIT 1
                FOR UPDATE
                FOR UPDATE
                """,
                (
                    order_code,
                )
            ).fetchone()


            if not order:

                conn.rollback()

                return jsonify({

                    "success": False,

                    "error":
                        "Payment order not found."

                }), 404


            # =============================================
            # IDEMPOTENCY / STATE CHECK
            # =============================================

            if order["status"] == "approved":

                conn.rollback()

                return jsonify({

                    "success": False,

                    "error":
                        "This payment has already been approved."

                }), 409


            if order["status"] != "pending":

                conn.rollback()

                return jsonify({

                    "success": False,

                    "error":
                        "Only pending payments can be approved."

                }), 409


            if not order["utr"]:

                conn.rollback()

                return jsonify({

                    "success": False,

                    "error":
                        "Payment has no transaction reference."

                }), 400


            # =============================================
            # FINAL DUPLICATE-CREDIT PROTECTION
            #
            # Even if the HTTP request is replayed,
            # the same payment order must never generate
            # credits more than once.
            # =============================================

            existing_credit = conn.execute(
                """
                SELECT id

                FROM studio_credit_transactions

                WHERE payment_order_id = %s

                LIMIT 1
                """,
                (
                    order["id"],
                )
            ).fetchone()


            if existing_credit:

                conn.rollback()

                return jsonify({

                    "success": False,

                    "error":
                        "Credits were already issued for this payment."

                }), 409


            # =============================================
            # GET OR CREATE USER WALLET
            # =============================================

            conn.execute(
                """
                INSERT INTO
                studio_credit_wallets
                (
                    "user",
                    balance,
                    lifetime_purchased,
                    lifetime_used
                )

                VALUES (%s, 0, 0, 0)
                ON CONFLICT ("user") DO NOTHING
                """,
                (
                    order["user"],
                )
            )


            wallet = conn.execute(
                """
                SELECT

                    id,
                    balance,
                    lifetime_purchased

                FROM studio_credit_wallets

                WHERE user = %s

                LIMIT 1
                """,
                (
                    order["user"],
                )
            ).fetchone()


            if not wallet:

                raise RuntimeError(
                    "Unable to load user credit wallet."
                )


            balance_before = int(
                wallet["balance"]
            )

            credits_added = int(
                order["credits"]
            )

            balance_after = (
                balance_before
                + credits_added
            )


            # =============================================
            # UPDATE WALLET
            # =============================================

            conn.execute(
                """
                UPDATE studio_credit_wallets

                SET

                    balance = %s,

                    lifetime_purchased =
                        lifetime_purchased + %s,

                    updated_at =
                        CURRENT_TIMESTAMP

                WHERE user = %s
                """,
                (
                    balance_after,
                    credits_added,
                    order["user"]
                )
            )


            # =============================================
            # CREATE PERMANENT CREDIT LEDGER ENTRY
            # =============================================

            conn.execute(
                """
                INSERT INTO studio_credit_transactions
                (
                    user,
                    transaction_type,
                    credits,
                    balance_before,
                    balance_after,
                    payment_order_id,
                    generation_job_id,
                    description
                )

                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    order["user"],

                    "purchase",

                    credits_added,

                    balance_before,

                    balance_after,

                    order["id"],

                    None,

                    (
                        "Credits purchased through "
                        + order["order_code"]
                    )
                )
            )


            # =============================================
            # MARK PAYMENT APPROVED
            # =============================================

            cursor = conn.execute(
                """
                UPDATE studio_payment_orders

                SET

                    status = 'approved',

                    verified_at =
                        CURRENT_TIMESTAMP,

                    verified_by = %s,

                    rejection_reason = NULL

                WHERE id = %s
                AND status = 'pending'
                """,
                (
                    admin_user,
                    order["id"]
                )
            )


            if cursor.rowcount != 1:

                raise RuntimeError(
                    "Payment approval state changed unexpectedly."
                )


            # =============================================
            # COMMIT EVERYTHING TOGETHER
            # =============================================

            conn.commit()


            return jsonify({

                "success": True,

                "message":
                    "Payment approved and credits added.",

                "order": {

                    "order_code":
                        order["order_code"],

                    "user":
                        order["user"],

                    "credits_added":
                        credits_added,

                    "balance_before":
                        balance_before,

                    "balance_after":
                        balance_after,

                    "status":
                        "approved"

                }

            }), 200


        except Exception as error:

            try:

                conn.rollback()

            except Exception:

                pass


            print(
                "ROOT PAYMENT APPROVAL ERROR:",
                error
            )


            return jsonify({

                "success": False,

                "error":
                    "Unable to approve payment."

            }), 500


        finally:

            conn.close()


    # =====================================================
    # REJECT PAYMENT
    # =====================================================

    @root_bp.route(
        "/root/api/payments/<order_code>/reject",
        methods=["POST"]
    )
    def root_reject_payment(order_code):
        admin_user = session.get(
            "user"
        )

        if not admin_user:

            return jsonify({

                "success": False,

                "error":
                    "Unauthorized."

            }), 401


        data = request.get_json(
            silent=True
        ) or {}


        reason = (
            str(
                data.get("reason")
                or ""
            )
            .strip()
        )


        if not reason:

            return jsonify({

                "success": False,

                "error":
                    "Rejection reason is required."

            }), 400


        if len(reason) > 500:

            return jsonify({

                "success": False,

                "error":
                    "Rejection reason is too long."

            }), 400


        conn = db()

        try:

            order = conn.execute(
                """
                SELECT

                    id,
                    order_code,
                    user,
                    status

                FROM studio_payment_orders

                WHERE order_code = %s

                LIMIT 1
                """,
                (
                    order_code,
                )
            ).fetchone()


            if not order:

                conn.rollback()

                return jsonify({

                    "success": False,

                    "error":
                        "Payment order not found."

                }), 404


            if order["status"] != "pending":

                conn.rollback()

                return jsonify({

                    "success": False,

                    "error":
                        "Only pending payments can be rejected."

                }), 409


            cursor = conn.execute(
                """
                UPDATE studio_payment_orders

                SET

                    status = 'rejected',

                    verified_at =
                        CURRENT_TIMESTAMP,

                    verified_by = %s,

                    rejection_reason = %s

                WHERE id = %s
                AND status = 'pending'
                """,
                (
                    admin_user,
                    reason,
                    order["id"]
                )
            )


            if cursor.rowcount != 1:

                raise RuntimeError(
                    "Payment rejection state changed unexpectedly."
                )


            conn.commit()


            return jsonify({

                "success": True,

                "message":
                    "Payment rejected.",

                "order": {

                    "order_code":
                        order["order_code"],

                    "user":
                        order["user"],

                    "status":
                        "rejected",

                    "rejection_reason":
                        reason

                }

            }), 200


        except Exception as error:

            try:

                conn.rollback()

            except Exception:

                pass


            print(
                "ROOT PAYMENT REJECTION ERROR:",
                error
            )


            return jsonify({

                "success": False,

                "error":
                    "Unable to reject payment."

            }), 500


        finally:

            conn.close()
