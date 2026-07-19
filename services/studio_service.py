"""
Lionex Studio service layer.

Handles business logic for AI-powered creator workflows,
including image generation, video generation, projects,
templates, generation history, and Studio assets.
"""


class StudioService:
    """Service interface for Lionex Studio operations."""

    @staticmethod
    def get_supported_generation_types():
        """Return generation capabilities supported by Studio."""
        return [
            "image",
            "video",
        ]
