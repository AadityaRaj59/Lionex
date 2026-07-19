"""
Configuration for Lionex AI Studio.

Defines supported generation modes and shared Studio settings.
Model-specific configuration can be registered here as the
generation infrastructure expands.
"""

STUDIO_GENERATION_TYPES = {
    "image": {
        "enabled": True,
        "label": "Image Generation",
    },
    "video": {
        "enabled": True,
        "label": "Video Generation",
    },
}

DEFAULT_GENERATION_TYPE = "image"
