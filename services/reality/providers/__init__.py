"""Provider registry.

Empty by default, on purpose: no vendor integration has been verified or
approved (see docs/REALITY_PROVIDER_SETUP.md). With no provider, Reality
still validates and pre-processes captures, then marks the job 'blocked'
with error_code 'provider_not_configured' instead of pretending to succeed.
"""

from services.reality.providers.base import ReconstructionProvider

_REGISTRY = []


def register(provider):
    if not isinstance(provider, ReconstructionProvider):
        raise TypeError("provider must implement ReconstructionProvider")
    _REGISTRY.append(provider)


def unregister_all():
    _REGISTRY.clear()


def provider_for(job_type):
    for provider in _REGISTRY:
        if job_type in provider.job_types:
            return provider
    return None


def provider_by_name(name):
    for provider in _REGISTRY:
        if provider.name == name:
            return provider
    return None


def available():
    return [{"name": p.name, "job_types": sorted(p.job_types)} for p in _REGISTRY]
