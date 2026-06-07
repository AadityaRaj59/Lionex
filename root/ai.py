from flask import (
    render_template,
    redirect,
    url_for
)

from root.auth import require_root


def register_ai_routes(root_bp):

    # ================= AI DASHBOARD =================

    @root_bp.route("/root/ai")
    @require_root
    def root_ai():

        from ai.ai_profiles import AI_PROFILES

        citizens = []

        for username, profile in AI_PROFILES.items():

            citizens.append({

                "username": username,

                "name": profile.get(
                    "name",
                    username
                ),

                "bio": profile.get(
                    "bio",
                    ""
                ),

                "enabled": profile.get(
                    "enabled",
                    True
                ),

                "personality": profile.get(
                    "personality",
                    ""
                ),

                "category": profile.get(
                    "category",
                    "general"
                )
            })

        return render_template(
            "root/ai.html",
            citizens=citizens
        )

    # ================= AI PROFILE =================

    @root_bp.route(
        "/root/ai/<username>"
    )
    @require_root
    def root_ai_profile(username):

        from ai.ai_profiles import AI_PROFILES

        profile = AI_PROFILES.get(
            username
        )

        if not profile:
            return "AI Citizen Not Found", 404

        return render_template(
            "root/ai_profile.html",
            username=username,
            profile=profile
        )

    # ================= MEMORY =================

    @root_bp.route(
        "/root/ai/<username>/memory"
    )
    @require_root
    def root_ai_memory(username):

        memory = []

        try:

            from ai.ai_memory import (
                get_memory
            )

            memory = get_memory(
                username
            )

        except Exception as e:

            print(e)

        return render_template(
            "root/ai_memory.html",
            username=username,
            memory=memory
        )

    # ================= FORCE POST =================

    @root_bp.route(
        "/root/ai/<username>/force-post"
    )
    @require_root
    def root_force_post(username):

        try:

            from ai.ai_posts import (
                create_ai_post
            )

            create_ai_post(
                username
            )

        except Exception as e:

            print(e)

        return redirect(
            url_for(
                "root.root_ai"
            )
        )

    # ================= FORCE COMMENT =================

    @root_bp.route(
        "/root/ai/<username>/force-comment"
    )
    @require_root
    def root_force_comment(username):

        try:

            from ai.ai_comments import (
                generate_ai_comment
            )

            generate_ai_comment(
                username
            )

        except Exception as e:

            print(e)

        return redirect(
            url_for(
                "root.root_ai"
            )
        )

    # ================= FORCE DM =================

    @root_bp.route(
        "/root/ai/<username>/force-dm"
    )
    @require_root
    def root_force_dm(username):

        # Future:
        # Select recipient
        # Generate DM
        # Send DM

        return redirect(
            url_for(
                "root.root_ai"
            )
        )

    # ================= FORCE NEWS POST =================

    @root_bp.route(
        "/root/ai/<username>/force-news"
    )
    @require_root
    def root_force_news(username):

        # Future:
        # AI news publishing

        return redirect(
            url_for(
                "root.root_ai"
            )
        )

    # ================= ENABLE AI =================

    @root_bp.route(
        "/root/ai/<username>/enable"
    )
    @require_root
    def root_enable_ai(username):

        # Future:
        # Store enabled state

        return redirect(
            url_for(
                "root.root_ai"
            )
        )

    # ================= DISABLE AI =================

    @root_bp.route(
        "/root/ai/<username>/disable"
    )
    @require_root
    def root_disable_ai(username):

        # Future:
        # Store disabled state

        return redirect(
            url_for(
                "root.root_ai"
            )
        )

    # ================= RESET MEMORY =================

    @root_bp.route(
        "/root/ai/<username>/reset-memory"
    )
    @require_root
    def root_reset_memory(username):

        # Future:
        # Delete memory vectors
        # Delete conversation memory
        # Reset citizen state

        return redirect(
            url_for(
                "root.root_ai"
            )
        )

    # ================= PERSONALITY EDITOR =================

    @root_bp.route(
        "/root/ai/<username>/personality"
    )
    @require_root
    def root_ai_personality(username):

        # Future:
        # Personality editor

        return redirect(
            url_for(
                "root.root_ai"
            )
        )

    # ================= AI ANALYTICS =================

    @root_bp.route(
        "/root/ai/<username>/analytics"
    )
    @require_root
    def root_ai_analytics(username):

        # Future:
        # Post count
        # Comment count
        # DM count
        # Engagement
        # User interactions

        return redirect(
            url_for(
                "root.root_ai"
            )
        )

    # ================= AI SAFETY =================

    @root_bp.route(
        "/root/ai/<username>/safety"
    )
    @require_root
    def root_ai_safety(username):

        # Future:
        # Safety violations
        # Toxicity
        # Jailbreak attempts
        # Reports

        return redirect(
            url_for(
                "root.root_ai"
            )
        )
