from flask import (
    redirect,
    url_for
)

from root.auth import require_root

from root.services.moderation_service import (
    verify_user,
    unverify_user,
    ban_user,
    unban_user,
    promote_user,
    demote_user,
    delete_user,
    hide_user,
    unhide_user
)


def register_moderation_routes(root_bp):

    # ================= VERIFY =================

    @root_bp.route("/root/user/<username>/verify")
    @require_root
    def root_verify_user(username):

        verify_user(username)

        return redirect(
            url_for(
                "root.root_user_view",
                username=username
            )
        )

    # ================= UNVERIFY =================

    @root_bp.route("/root/user/<username>/unverify")
    @require_root
    def root_unverify_user(username):

        unverify_user(username)

        return redirect(
            url_for(
                "root.root_user_view",
                username=username
            )
        )

    # ================= BAN =================

    @root_bp.route("/root/user/<username>/ban")
    @require_root
    def root_ban_user(username):

        ban_user(username)

        return redirect(
            url_for(
                "root.root_user_view",
                username=username
            )
        )

    # ================= UNBAN =================

    @root_bp.route("/root/user/<username>/unban")
    @require_root
    def root_unban_user(username):

        unban_user(username)

        return redirect(
            url_for(
                "root.root_user_view",
                username=username
            )
        )

    # ================= PROMOTE =================

    @root_bp.route("/root/user/<username>/promote")
    @require_root
    def root_promote_user(username):

        promote_user(username)

        return redirect(
            url_for(
                "root.root_user_view",
                username=username
            )
        )

    # ================= DEMOTE =================

    @root_bp.route("/root/user/<username>/demote")
    @require_root
    def root_demote_user(username):

        demote_user(username)

        return redirect(
            url_for(
                "root.root_user_view",
                username=username
            )
        )

    # ================= DELETE =================

    @root_bp.route("/root/user/<username>/delete")
    @require_root
    def root_delete_user(username):

        delete_user(username)

        return redirect(
            url_for(
                "root.root_users"
            )
        )

    # ================= HIDE =================

    @root_bp.route("/root/user/<username>/hide")
    @require_root
    def root_hide_user(username):

        hide_user(username)

        return redirect(
            url_for(
                "root.root_user_view",
                username=username
            )
        )

    # ================= UNHIDE =================

    @root_bp.route("/root/user/<username>/unhide")
    @require_root
    def root_unhide_user(username):

        unhide_user(username)

        return redirect(
            url_for(
                "root.root_user_view",
                username=username
            )
        )
