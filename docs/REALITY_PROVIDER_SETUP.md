# Lionex Reality — Reconstruction providers

**Status: PENDING.** No vendor integration exists yet. The registry in `services/reality/providers/__init__.py` is empty on purpose.

## Why none was added

The spec names Polycam, Pointcosm, Meshy and Tripo. They don't offer the same things: some do full-scene capture, some do image- or text-to-object generation. Their API access, commercial terms and pricing change, and none of them has been verified or approved for Lionex. Writing an adapter against guessed endpoints would produce an "API wrapper that isn't a working integration", which the spec forbids. Choosing a paid API also needs the owner's cost approval (spec Part 18).

## What works without a provider

Upload → content validation → malware scan → image quality checks and de-duplication, or video frame extraction → coverage report → the job ends `blocked` with `error_code: provider_not_configured` and a message saying the integration is pending. The usage reservation is released.

## Adding a provider

1. Confirm API access, licence for commercial use, data retention terms and per-job cost.
2. Implement `ReconstructionProvider` (`services/reality/providers/base.py`):
   - `name`, `job_types` (`image_reconstruction`, `video_reconstruction`, `object_generation`), `download_hosts`
   - `submit(job_type, input_paths, options) -> provider_job_id`
   - `poll(provider_job_id) -> ProviderStatus(state, progress, outputs=[ProviderOutput(kind, filename, url)])`
   - `cancel(provider_job_id)`
   - Raise `ProviderTransientError` for 429/5xx/network errors (the worker retries with backoff) and `ProviderError` for permanent failures.
3. Read the key from an environment variable inside the adapter. Never return it in any API response.
4. Register it at startup, for example in `services/reality/providers/__init__.py`, only when its key is set.
5. Outputs: GLB (`kind="mesh"` or `"object_model"`) and PLY (`kind="gaussian_splat"`) are accepted and checked by content. Zips are extracted safely.
6. Add a test modelled on `FakeProvider` in `tests/reality/test_api.py`, plus one recorded live run.
