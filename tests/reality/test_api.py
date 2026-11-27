"""API, ownership, revision and worker tests against a real PostgreSQL."""

import io
import zipfile

import pytest

from services.reality.providers.base import (
    ProviderOutput, ProviderStatus, ProviderTransientError, ReconstructionProvider,
)
from tests.reality.helpers import make_video, noise_jpeg


def upload_images(client, project_id, count, start=0):
    files = [(io.BytesIO(noise_jpeg(start + i)), f"photo{i}.jpg") for i in range(count)]
    return client.post(f"/reality/api/projects/{project_id}/upload?kind=image",
                       data={"files": files}, content_type="multipart/form-data")


def scene_of(client, project_id):
    body = client.get(f"/reality/api/projects/{project_id}/scene").get_json()
    return body["revision"]


def commit(client, project_id, base, operations, **extra):
    return client.post(f"/reality/api/projects/{project_id}/revisions",
                       json={"base_revision_id": base, "operations": operations, **extra})


# ------------------------------------------------------------- basics

def test_login_required(app):
    anon = app.test_client()
    assert anon.get("/reality/api/projects").status_code == 401
    assert anon.get("/reality").status_code == 302


def test_create_and_list_project(alice, project):
    listed = alice.get("/reality/api/projects").get_json()["projects"]
    assert [p["id"] for p in listed] == [project["id"]]
    revision = scene_of(alice, project["id"])
    assert revision["number"] == 1 and revision["source"] == "initial"
    assert revision["can_undo"] is False


@pytest.mark.parametrize("payload", [{}, {"title": "  "}, {"title": "x" * 121},
                                     {"title": "ok", "space_type": "spaceship"}])
def test_create_project_validation(alice, payload):
    assert alice.post("/reality/api/projects", json=payload).status_code == 422


def test_pages_render(alice, project):
    assert alice.get("/reality").status_code == 200
    page = alice.get(f"/reality/projects/{project['id']}")
    assert page.status_code == 200 and b"reality-workspace" in page.data


# ---------------------------------------------------------- ownership

def test_other_users_cannot_touch_a_project(alice, bob, project):
    pid = project["id"]
    upload_images(alice, pid, 1)
    asset_id = alice.get(f"/reality/api/projects/{pid}/assets").get_json()["assets"][0]["id"]
    checks = [
        bob.get(f"/reality/api/projects/{pid}"),
        bob.patch(f"/reality/api/projects/{pid}", json={"title": "mine"}),
        bob.post(f"/reality/api/projects/{pid}/archive"),
        bob.get(f"/reality/api/projects/{pid}/scene"),
        bob.get(f"/reality/api/projects/{pid}/assets"),
        upload_images(bob, pid, 1),
        commit(bob, pid, 1, [{"op": "add_object", "catalog_id": "desk"}]),
        bob.post(f"/reality/api/projects/{pid}/undo", json={}),
        bob.post(f"/reality/api/projects/{pid}/reconstruct", json={"mode": "image"}),
        bob.post(f"/reality/api/projects/{pid}/export"),
        bob.post(f"/reality/api/projects/{pid}/client-token"),
        bob.get(f"/reality/api/assets/{asset_id}/download"),
        bob.get(f"/reality/projects/{pid}"),
    ]
    assert [r.status_code for r in checks] == [404] * len(checks)
    assert bob.get("/reality/api/projects").get_json()["projects"] == []
    # and alice's project is unchanged
    assert alice.get(f"/reality/api/projects/{pid}").get_json()["project"]["title"] == "Test bedroom"


def test_signed_download_link_is_owner_bound_and_tamper_proof(app, alice, project):
    upload_images(alice, project["id"], 1)
    asset = alice.get(f"/reality/api/projects/{project['id']}/assets").get_json()["assets"][0]
    anon = app.test_client()
    ok = anon.get(asset["download_url"])
    assert ok.status_code == 200 and ok.headers["Cache-Control"] == "private, no-store"
    assert anon.get(asset["download_url"][:-3] + "abc").status_code == 404


# ------------------------------------------------------------ uploads

def test_upload_rejects_non_images_by_content(alice, project):
    fake = (io.BytesIO(b"<?php system($_GET['c']); ?>"), "photo.jpg")
    response = alice.post(f"/reality/api/projects/{project['id']}/upload?kind=image",
                          data={"files": [fake]}, content_type="multipart/form-data")
    assert response.status_code == 422
    assert response.get_json()["rejected"][0]["file"] == "photo.jpg"


def test_upload_accepts_valid_images(alice, project):
    response = upload_images(alice, project["id"], 3)
    body = response.get_json()
    assert response.status_code == 201 and len(body["accepted"]) == 3
    assert all(a["kind"] == "source_image" and a["mime_type"] == "image/jpeg" for a in body["accepted"])


def test_malware_scanning_fails_closed(app, alice, project, monkeypatch):
    import dataclasses
    from services.reality import runtime
    monkeypatch.setitem(runtime._state, "settings",
                        dataclasses.replace(runtime.settings(), require_malware_scan=True))
    from services import malware_scanner

    def unavailable(*args, **kwargs):
        raise malware_scanner.MalwareScannerError("scanner missing")

    monkeypatch.setattr(malware_scanner, "scan_upload", unavailable)
    response = upload_images(alice, project["id"], 1)
    assert response.status_code == 503 and response.get_json()["code"] == "scanner_unavailable"


# ---------------------------------------------------------- revisions

def test_revisions_conflict_undo_redo(alice, project):
    pid = project["id"]
    base = scene_of(alice, pid)["id"]
    first = commit(alice, pid, base, [{"op": "add_object", "id": "obj_bed00001", "catalog_id": "bed_king"}])
    assert first.status_code == 201
    rev2 = first.get_json()["revision"]
    assert rev2["number"] == 2 and len(rev2["scene"]["objects"]) == 1

    stale = commit(alice, pid, base, [{"op": "add_object", "catalog_id": "desk"}])
    assert stale.status_code == 409 and stale.get_json()["current_revision_id"] == rev2["id"]

    invalid = commit(alice, pid, rev2["id"], [{"op": "remove_object", "id": "obj_nothere1"}])
    assert invalid.status_code == 422
    assert scene_of(alice, pid)["id"] == rev2["id"]  # nothing applied

    undone = alice.post(f"/reality/api/projects/{pid}/undo", json={}).get_json()
    assert undone["moved"] and undone["revision"]["number"] == 1
    assert undone["revision"]["scene"]["objects"] == [] and undone["revision"]["can_redo"]
    redone = alice.post(f"/reality/api/projects/{pid}/redo", json={}).get_json()
    assert redone["revision"]["id"] == rev2["id"]

    history = alice.get(f"/reality/api/projects/{pid}/revisions").get_json()["revisions"]
    assert [r["number"] for r in history] == [2, 1]  # original preserved


def test_ai_source_revisions_are_restricted(alice, project):
    pid = project["id"]
    base = scene_of(alice, pid)["id"]
    response = commit(alice, pid, base, [{"op": "set_space_dimensions", "width": 4, "depth": 4, "height": 3}],
                      source="ai")
    assert response.status_code == 422


def test_redesign_endpoint_uses_gateway_and_validates(alice, project, monkeypatch):
    import json
    import ai.inference
    plan = {"summary": "Marble floor", "operations": [
        {"op": "set_surface_material", "surface": "floor", "material": "marble_white"}]}
    monkeypatch.setattr(ai.inference, "ask_ai", lambda messages, **kw: json.dumps(plan))
    body = alice.post(f"/reality/api/projects/{project['id']}/redesign",
                      json={"prompt": "Replace the flooring with polished white marble"}).get_json()
    assert body["success"] and body["operations"] == plan["operations"]
    assert scene_of(alice, project["id"])["number"] == 1  # proposal only, not applied

    def down(messages, **kw):
        raise RuntimeError("gateway down")

    monkeypatch.setattr(ai.inference, "ask_ai", down)
    failed = alice.post(f"/reality/api/projects/{project['id']}/redesign", json={"prompt": "x"})
    assert failed.status_code == 502


# ---------------------------------------------------------- unity client

def test_client_token_flow(app, alice, bob, project):
    pid = project["id"]
    issued = alice.post(f"/reality/api/projects/{pid}/client-token").get_json()
    unity = app.test_client()  # no cookies, like the Unity app
    headers = {"Authorization": f"Bearer {issued['token']}"}
    data = unity.get("/reality/api/client/project", headers=headers).get_json()
    assert data["project"]["id"] == pid and data["revision"]["number"] == 1

    posted = unity.post("/reality/api/client/revisions", headers=headers, json={
        "base_revision_id": data["revision"]["id"],
        "operations": [{"op": "add_object", "catalog_id": "armchair", "position": [1, 0, 1]}]})
    assert posted.status_code == 201 and posted.get_json()["revision"]["source"] == "unity"

    assert unity.get("/reality/api/client/project").status_code == 401
    bad = {"Authorization": "Bearer " + issued["token"][:-4] + "AAAA"}
    assert unity.get("/reality/api/client/project", headers=bad).status_code == 401
    # a token is useless against the cookie API
    assert unity.get(f"/reality/api/projects/{pid}", headers=headers).status_code == 401


def test_csrf_enforced_on_cookie_api_but_not_bearer_api(app, alice, project):
    pid = project["id"]
    issued = alice.post(f"/reality/api/projects/{pid}/client-token").get_json()
    headers = {"Authorization": f"Bearer {issued['token']}"}
    unity = app.test_client()
    base = unity.get("/reality/api/client/project", headers=headers).get_json()["revision"]["id"]
    app.config["WTF_CSRF_ENABLED"] = True
    try:
        # cookie-authenticated API without a CSRF token is refused
        assert alice.post("/reality/api/projects", json={"title": "x"}).status_code == 400
        assert commit(alice, pid, base, [{"op": "add_object", "catalog_id": "desk"}]).status_code == 400
        # bearer-authenticated Unity API is exempt and works
        response = unity.post("/reality/api/client/revisions", headers=headers, json={
            "base_revision_id": base, "operations": [{"op": "add_object", "catalog_id": "desk"}]})
        assert response.status_code == 201
    finally:
        app.config["WTF_CSRF_ENABLED"] = False


# ----------------------------------------------------------- jobs/worker

def test_reconstruct_requires_enough_photos(alice, project):
    upload_images(alice, project["id"], 2)
    response = alice.post(f"/reality/api/projects/{project['id']}/reconstruct", json={"mode": "image"})
    assert response.status_code == 422 and response.get_json()["code"] == "insufficient_capture"


def _usage(job_public_id):
    from utils.database import get_db
    with get_db() as conn:
        return conn.execute(
            "SELECT u.status FROM reality_generation_usage u JOIN reality_jobs j ON j.id = u.job_id "
            "WHERE j.public_id = %s", (job_public_id,)).fetchone()["status"]


def test_without_provider_job_is_blocked_honestly(alice, project):
    from services.reality import worker
    upload_images(alice, project["id"], 5)
    job = alice.post(f"/reality/api/projects/{project['id']}/reconstruct", json={"mode": "image"}).get_json()["job"]
    assert job["status"] == "queued" and _usage(job["id"]) == "reserved"
    while worker.run_once():
        pass
    done = alice.get(f"/reality/api/jobs/{job['id']}").get_json()["job"]
    assert done["status"] == "blocked" and done["error_code"] == "provider_not_configured"
    assert done["report"]["coverage"]["ready"] is True
    assert _usage(job["id"]) == "released"
    assert scene_of(alice, project["id"])["scene"]["environment"]["representation"] == "none"


class FakeProvider(ReconstructionProvider):
    """Test double returning a tiny GLB from disk. Never registered outside tests."""

    name = "fake"
    job_types = frozenset({"image_reconstruction", "video_reconstruction"})

    def __init__(self, glb_path, polls_before_done=1, transient_failures=0):
        self.glb_path, self.remaining = glb_path, polls_before_done
        self.transient_failures, self.submitted = transient_failures, []

    def submit(self, job_type, input_paths, options):
        if self.transient_failures:
            self.transient_failures -= 1
            raise ProviderTransientError("simulated 503")
        self.submitted.append(len(input_paths))
        return "fake-123"

    def poll(self, provider_job_id):
        if self.remaining > 0:
            self.remaining -= 1
            return ProviderStatus("processing", progress=50)
        return ProviderStatus("succeeded", outputs=[
            ProviderOutput("mesh", "room.glb", local_path=self.glb_path)])


@pytest.fixture
def fake_provider(tmp_path):
    from services.reality import providers
    glb = tmp_path / "room.glb"
    glb.write_bytes(b"glTF\x02\x00\x00\x00\x14\x00\x00\x00" + b"\0" * 8)
    provider = FakeProvider(glb)
    providers.register(provider)
    yield provider
    providers.unregister_all()


def _drain(job_id):
    """Run the worker, forcing poll times due so the test does not wait."""
    from services.reality import worker
    from utils.database import get_db
    for _ in range(20):
        with get_db() as conn:
            conn.execute("UPDATE reality_jobs SET next_poll_at = NOW() - INTERVAL '1 second' "
                         "WHERE public_id = %s AND next_poll_at IS NOT NULL", (job_id,))
        if not worker.run_once():
            break


def test_provider_success_stores_mesh_and_adds_revision(alice, project, fake_provider):
    upload_images(alice, project["id"], 5, start=100)
    job = alice.post(f"/reality/api/projects/{project['id']}/reconstruct", json={"mode": "image"}).get_json()["job"]
    _drain(job["id"])
    done = alice.get(f"/reality/api/jobs/{job['id']}").get_json()["job"]
    assert done["status"] == "succeeded", done
    assert fake_provider.submitted == [5]
    revision = scene_of(alice, project["id"])
    env = revision["scene"]["environment"]
    assert revision["source"] == "reconstruction" and env["representation"] == "mesh"
    assets = alice.get(f"/reality/api/projects/{project['id']}/assets").get_json()["assets"]
    assert any(a["id"] == env["mesh_asset_id"] and a["mime_type"] == "model/gltf-binary" for a in assets)
    assert _usage(job["id"]) == "consumed"
    assert alice.get(f"/reality/api/projects/{project['id']}").get_json()["project"]["status"] == "ready"


def test_transient_provider_errors_are_retried(alice, project, fake_provider):
    fake_provider.transient_failures = 1
    upload_images(alice, project["id"], 5, start=200)
    job = alice.post(f"/reality/api/projects/{project['id']}/reconstruct", json={"mode": "image"}).get_json()["job"]
    _drain(job["id"])
    done = alice.get(f"/reality/api/jobs/{job['id']}").get_json()["job"]
    assert done["status"] == "succeeded" and done["attempts"] >= 2


def test_cancel_and_active_job_limit(alice, project):
    pid = project["id"]
    upload_images(alice, pid, 5, start=300)
    jobs = [alice.post(f"/reality/api/projects/{pid}/reconstruct", json={"mode": "image"}) for _ in range(3)]
    assert [j.status_code for j in jobs] == [202, 202, 429]  # limit is 2 in tests
    first = jobs[0].get_json()["job"]["id"]
    cancelled = alice.post(f"/reality/api/jobs/{first}/cancel").get_json()["job"]
    assert cancelled["status"] == "cancelled" and _usage(first) == "released"
    assert alice.post(f"/reality/api/jobs/{first}/cancel").status_code == 409
    alice.post(f"/reality/api/jobs/{jobs[1].get_json()['job']['id']}/cancel")


def test_video_pipeline_extracts_and_dedupes_frames(alice, project, tmp_path):
    from services.reality import worker
    video = make_video(tmp_path / "walk.mp4", seconds=4)
    with open(video, "rb") as handle:
        up = alice.post(f"/reality/api/projects/{project['id']}/upload?kind=video",
                        data={"files": [(handle, "walk.mp4")]}, content_type="multipart/form-data")
    assert up.status_code == 201, up.get_json()
    asset = up.get_json()["accepted"][0]
    assert asset["mime_type"] == "video/mp4" and 3.5 < asset["duration_seconds"] < 4.5
    job = alice.post(f"/reality/api/projects/{project['id']}/reconstruct", json={"mode": "video"}).get_json()["job"]
    while worker.run_once():
        pass
    done = alice.get(f"/reality/api/jobs/{job['id']}").get_json()["job"]
    frames = done["report"]["frames"]
    assert frames["extracted"] >= 6 and frames["kept"] <= frames["extracted"]
    assert done["status"] in ("blocked", "failed")  # no provider configured
    listed = alice.get(f"/reality/api/projects/{project['id']}/assets?frames=1").get_json()["assets"]
    assert sum(a["kind"] == "frame" for a in listed) == frames["kept"]


def test_video_too_long_is_rejected(app, alice, project, tmp_path, monkeypatch):
    import dataclasses
    from services.reality import runtime
    monkeypatch.setitem(runtime._state, "settings",
                        dataclasses.replace(runtime.settings(), max_video_seconds=5))
    video = make_video(tmp_path / "long.mp4", seconds=7)
    with open(video, "rb") as handle:
        response = alice.post(f"/reality/api/projects/{project['id']}/upload?kind=video",
                              data={"files": [(handle, "long.mp4")]}, content_type="multipart/form-data")
    assert response.status_code == 422


# -------------------------------------------------------------- export

def test_export_bundle(alice, project, fake_provider):
    pid = project["id"]
    upload_images(alice, pid, 5, start=400)
    job = alice.post(f"/reality/api/projects/{pid}/reconstruct", json={"mode": "image"}).get_json()["job"]
    _drain(job["id"])
    export = alice.post(f"/reality/api/projects/{pid}/export").get_json()["export"]
    response = alice.get(f"/reality/api/assets/{export['id']}/download")
    assert response.status_code == 200 and "attachment" in response.headers["Content-Disposition"]
    with zipfile.ZipFile(io.BytesIO(response.data)) as bundle:
        names = set(bundle.namelist())
        assert {"scene.json", "manifest.json"} <= names
        assert any(n.startswith("assets/") and n.endswith(".glb") for n in names)


# ------------------------------------------------------------- pairing

def test_headset_pairing_flow(app, alice, project):
    headset = app.test_client()  # no cookies, like a Quest
    started = headset.post("/reality/api/client/pair/start", json={"device_label": "Quest 3"})
    assert started.status_code == 201
    start = started.get_json()
    assert len(start["code"]) == 9 and start["code"][4] == "-"

    poll = {"device_secret": start["device_secret"]}
    assert headset.post("/reality/api/client/pair/poll", json=poll).status_code == 202  # pending

    claimed = alice.post(f"/reality/api/projects/{project['id']}/pair", json={"code": start["code"].lower()})
    assert claimed.status_code == 200 and claimed.get_json()["device_label"] == "Quest 3"

    paired = headset.post("/reality/api/client/pair/poll", json=poll).get_json()
    assert paired["status"] == "paired" and paired["project_id"] == project["id"]
    data = headset.get("/reality/api/client/project", headers={"Authorization": f"Bearer {paired['token']}"})
    assert data.status_code == 200 and data.get_json()["project"]["id"] == project["id"]

    # the token is delivered once; the code cannot be reused
    assert headset.post("/reality/api/client/pair/poll", json=poll).status_code == 410
    again = alice.post(f"/reality/api/projects/{project['id']}/pair", json={"code": start["code"]})
    assert again.status_code == 404


def test_pairing_rejects_bad_codes_and_foreign_projects(app, alice, bob, project):
    headset = app.test_client()
    start = headset.post("/reality/api/client/pair/start", json={}).get_json()
    assert alice.post(f"/reality/api/projects/{project['id']}/pair", json={"code": "ABCD-EFG0"}).status_code == 422
    assert alice.post(f"/reality/api/projects/{project['id']}/pair", json={"code": "AAAA-AAAA"}).status_code == 404
    # bob cannot bind a headset to alice's project, and the code stays usable
    assert bob.post(f"/reality/api/projects/{project['id']}/pair", json={"code": start["code"]}).status_code == 404
    assert headset.post("/reality/api/client/pair/poll", json={"device_secret": start["device_secret"]}).status_code == 202
    assert headset.post("/reality/api/client/pair/poll", json={"device_secret": "x" * 43}).status_code == 410


def test_pairing_codes_expire(app, alice, project):
    from utils.database import get_db
    headset = app.test_client()
    start = headset.post("/reality/api/client/pair/start", json={}).get_json()
    with get_db() as conn:
        conn.execute("UPDATE reality_pairings SET expires_at = NOW() - INTERVAL '1 second' "
                     "WHERE claimed_at IS NULL")
    assert alice.post(f"/reality/api/projects/{project['id']}/pair", json={"code": start["code"]}).status_code == 404
    assert headset.post("/reality/api/client/pair/poll",
                        json={"device_secret": start["device_secret"]}).status_code == 410


def test_pairing_stores_only_hashes(app, project):
    from utils.database import get_db
    start = app.test_client().post("/reality/api/client/pair/start", json={}).get_json()
    plain_code = start["code"].replace("-", "")
    with get_db() as conn:
        rows = conn.execute("SELECT code_hash, device_secret_hash FROM reality_pairings").fetchall()
    flat = " ".join(r["code_hash"] + r["device_secret_hash"] for r in rows)
    assert plain_code not in flat and start["device_secret"] not in flat
