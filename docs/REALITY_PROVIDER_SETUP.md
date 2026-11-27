# Lionex Reality — Reconstruction providers

**Status: PENDING.** No vendor integration exists yet. The registry in `services/reality/providers/__init__.py` is empty on purpose.

## Research and recommendation (2026-11-27)

Researched from public web sources; **nothing was signed up for or bought**. Prices change, so confirm on each vendor's own pricing page before deciding. "Vendor claim" means only the vendor's marketing says so.

Lionex Reality needs two different kinds of service:

### A. Room reconstruction (photos/video of a real room → 3D environment)

| Option | What it does | Fit for Reality | Cost (as found) | Caveats |
|---|---|---|---|---|
| **MakeSplat API** | MP4/MOV in → Gaussian-splat `.ply` in about 10 min, optional textured `.glb` mesh | **Best fit.** Matches the existing video pipeline and accepted outputs (PLY + GLB) exactly | 1 credit per splat, +0.5 for the mesh (refunded if the mesh fails); 1.5 free credits for new accounts. Vendor's own page | Small vendor: check terms, data retention, uptime and commercial licence before production |
| **Self-hosted** (COLMAP + nerfstudio / gsplat) | Open-source splat training on your own GPU | Good for privacy and cost at volume | Free software; needs an NVIDIA CUDA GPU plus ops work | You run the queue and GPUs; quality depends on tuning |
| **Polycam Enterprise** | API to list and export captures already made **in the Polycam app** (mesh, GLTF, OBJ, LAS) | Weak: no upload-and-reconstruct endpoint was found; users would scan in Polycam first | Enterprise only, API is an add-on in beta. A third party reports $1,200/user/year with a 3-user minimum (unverified) | Only worth it if your team already captures with Polycam |
| KIRI Engine, Luma AI | Both have APIs | Possible alternatives | KIRI: $500 minimum top-up (claim from a competitor's page, unverified). Luma: API rates not found | Verify directly |

### B. Furniture / object generation (text or a product photo → a 3D model to place)

| Option | Cost (as found) | Notes |
|---|---|---|
| **Meshy API** | Image-to-3D: 20 credits mesh only, 30 with 2K textures (meshy-7.1 / meshy-6); 5 / 15 on meshy-6-lite. Prepaid credits; **failed tasks are refunded** (official docs) | Clear official docs and pricing table. The dollar price per credit depends on the plan and wasn't confirmed. Check the commercial licence for your plan |
| **Tripo API** | Image-to-3D $0.20 without texture, $0.30 with (100 credits = $1, pay as you go; official developer page) | Commercial rights for API output are stated only on Tripo's blog; third parties say they're unclear. Confirm in the ToS or with business@tripo3d.ai |

### Recommendation

1. **Room scans: MakeSplat** for a first integration. Plan a self-hosted pipeline later if volume or privacy demands it.
2. **Furniture generation: Meshy**, for its clear pricing, refunds on failure and good docs. Tripo is the cheaper alternative once its commercial terms are confirmed in writing.
3. Before integrating, the owner needs to confirm the commercial licence, data retention and deletion, and the per-scan cost, then create an account and put its API key in the server environment (never in Unity or the browser).

Sources: [MakeSplat API](https://makesplat.com/gaussian-splatting-api) · [Meshy API pricing](https://docs.meshy.ai/en/api/pricing) · [Meshy credit costs](https://help.meshy.ai/en/articles/10000507-how-many-credits-does-each-generation-task-cost) · [Tripo developer pricing](https://developers.tripo3d.ai/en/pricing) · [Tripo commercial-use blog](https://www.tripo3d.ai/blog/commercial-use-ai-3d-models) · [Polycam Content Management API](https://learn.poly.cam/hc/en-us/articles/49623303995284-Content-Management-API-BETA) · [Polycam Enterprise](https://poly.cam/pricing/enterprise-plan) · [Gaussian splatting tools compared](https://www.thefuture3d.com/blog/gaussian-splatting-software-tools-compared-2026/)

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
