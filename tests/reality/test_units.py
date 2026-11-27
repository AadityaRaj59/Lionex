"""Unit tests that need no database."""

import json
import time
import zipfile

import pytest

from services.reality import redesign, scene, tokens
from services.reality.providers.base import ProviderError, identify_model_file, safe_extract_zip
from services.reality.storage import PrivateStorage, StorageError


# ----------------------------------------------------------------- scene

def test_new_scene_has_no_invented_measurements():
    s = scene.new_scene("bedroom")
    assert s["space"]["dimensions"] is None
    assert s["environment"]["representation"] == "none"


def test_add_catalog_object_registers_preset_material():
    s = scene.new_scene()
    out, results = scene.apply_operations(s, [{"op": "add_object", "catalog_id": "bed_king", "position": [0, 0, 1]}])
    obj = out["objects"][0]
    assert obj["catalog_id"] == "bed_king" and obj["size_source"] == "catalog"
    assert obj["material"] == "oak_wood" and "oak_wood" in out["materials"]
    assert results[0]["added_object"] == obj["id"]
    assert s["objects"] == []  # input never mutated


def test_batch_is_all_or_nothing():
    s = scene.new_scene()
    ops = [{"op": "add_object", "catalog_id": "sofa_3"}, {"op": "remove_object", "id": "obj_missing1"}]
    with pytest.raises(scene.SceneValidationError) as err:
        scene.apply_operations(s, ops)
    assert "Operation 2" in str(err.value)
    assert s["objects"] == []


@pytest.mark.parametrize("op", [
    {"op": "add_object", "catalog_id": "bed_king", "position": [0, 0, 1e9]},
    {"op": "add_object", "catalog_id": "bed_king", "position": [0, float("nan"), 0]},
    {"op": "add_object", "catalog_id": "../../etc/passwd"},
    {"op": "add_object", "catalog_id": "bed_king", "script": "alert(1)"},
    {"op": "add_object", "asset_id": "ast_notmine1234"},
    {"op": "set_surface_material", "surface": "roof", "material": "oak_wood"},
    {"op": "set_surface_material", "surface": "floor", "material": "unobtainium"},
    {"op": "upsert_material", "id": "Bad Id", "color": "#FFFFFF"},
    {"op": "upsert_material", "id": "gold2", "color": "red"},
    {"op": "add_light", "type": "laser"},
    {"op": "exec", "code": "import os"},
    "not-an-object",
])
def test_invalid_operations_are_rejected(op):
    with pytest.raises(scene.SceneValidationError):
        scene.apply_operations(scene.new_scene(), [op])


def test_ai_cannot_set_measurements():
    op = {"op": "set_space_dimensions", "width": 4, "depth": 5, "height": 3}
    with pytest.raises(scene.SceneValidationError):
        scene.apply_operations(scene.new_scene(), [op], allowed=scene.AI_ALLOWED_OPS)
    out, _ = scene.apply_operations(scene.new_scene(), [op])  # a user may
    assert out["space"]["dimensions"]["source"] == "user"


def test_locked_objects_cannot_be_edited():
    s, _ = scene.apply_operations(scene.new_scene(), [
        {"op": "add_object", "id": "obj_bed00001", "catalog_id": "bed_king"},
        {"op": "lock_object", "id": "obj_bed00001", "locked": True},
    ])
    with pytest.raises(scene.SceneValidationError):
        scene.apply_operations(s, [{"op": "remove_object", "id": "obj_bed00001"}])


def test_replace_keeps_identity_and_transform():
    s, _ = scene.apply_operations(scene.new_scene(), [
        {"op": "add_object", "id": "obj_bed00001", "catalog_id": "bed_queen", "position": [1, 0, 2],
         "rotation_deg": [0, 90, 0]},
    ])
    out, _ = scene.apply_operations(s, [{"op": "replace_object", "id": "obj_bed00001",
                                         "catalog_id": "bed_king", "material": "walnut_wood"}])
    obj = out["objects"][0]
    assert obj["id"] == "obj_bed00001" and obj["catalog_id"] == "bed_king"
    assert obj["transform"]["position"] == [1.0, 0.0, 2.0]
    assert obj["transform"]["rotation_deg"] == [0.0, 90.0, 0.0]
    assert obj["material"] == "walnut_wood"


def test_project_asset_can_be_placed():
    out, _ = scene.apply_operations(scene.new_scene(), [{"op": "add_object", "asset_id": "ast_chair123"}],
                                    context={"object_asset_ids": {"ast_chair123"}})
    assert out["objects"][0]["asset_id"] == "ast_chair123"


def test_text_is_sanitized():
    out, _ = scene.apply_operations(scene.new_scene(), [
        {"op": "add_object", "catalog_id": "desk", "name": "  My\x00 desk\n "}])
    assert out["objects"][0]["name"] == "My desk"


# -------------------------------------------------------------- redesign

PLAN = {"summary": "Luxury bedroom", "operations": [
    {"op": "add_object", "catalog_id": "bed_king", "position": [0, 0, 0], "material": "walnut_wood"},
    {"op": "set_surface_material", "surface": "floor", "material": "marble_white"},
    {"op": "add_light", "type": "point", "name": "Cove", "color": "#FFD9A0", "intensity": 3,
     "position": [0, 2.6, 0]},
]}


def test_redesign_valid_plan_in_code_fence():
    text = "Here you go:\n```json\n" + json.dumps(PLAN) + "\n```"
    result = redesign.propose("make it luxurious", scene.new_scene("bedroom"), {}, ask=lambda m: text)
    assert result["preview_summary"]["objects"] == 1
    assert len(result["operations"]) == 3


def test_redesign_prompt_carries_catalog_and_no_measurements():
    captured = {}

    def ask(messages):
        captured["m"] = messages
        return json.dumps(PLAN)

    redesign.propose("add a bed", scene.new_scene("bedroom"), {}, ask=ask)
    user = captured["m"][1]["content"]
    assert "bed_king" in user and '"measured_dimensions":null' in user


@pytest.mark.parametrize("reply,status", [
    ("I cannot help with that.", 502),
    (json.dumps({"operations": [{"op": "set_space_dimensions", "width": 3, "depth": 3, "height": 3}]}), 422),
    (json.dumps({"operations": [{"op": "add_object", "catalog_id": "spaceship"}]}), 422),
])
def test_redesign_rejects_bad_plans(reply, status):
    with pytest.raises(redesign.RedesignError) as err:
        redesign.propose("x", scene.new_scene(), {}, ask=lambda m: reply)
    assert err.value.status == status


def test_redesign_gateway_outage_is_reported_not_faked():
    def ask(messages):
        raise RuntimeError("Lion v1.0 returned 503")

    with pytest.raises(redesign.RedesignError) as err:
        redesign.propose("x", scene.new_scene(), {}, ask=ask)
    assert err.value.status == 502


# ----------------------------------------------------------------- tokens

def test_client_token_roundtrip_and_tamper():
    token = tokens.issue_client_token("s3cret", "alice", "prj_abc")
    claims = tokens.verify_client_token("s3cret", token, 60)
    assert claims["u"] == "alice" and "scene:write" in claims["s"]
    with pytest.raises(tokens.TokenError):
        tokens.verify_client_token("other-secret", token, 60)
    with pytest.raises(tokens.TokenError):
        tokens.verify_client_token("s3cret", token[:-2] + "xx", 60)
    # a download token is not a client token
    with pytest.raises(tokens.TokenError):
        tokens.verify_client_token("s3cret", tokens.issue_download_token("s3cret", "alice", "ast_x"), 60)


def test_client_token_expires():
    token = tokens.issue_client_token("s3cret", "alice", "prj_abc")
    time.sleep(1.1)
    with pytest.raises(tokens.TokenError):
        tokens.verify_client_token("s3cret", token, 0)


# ---------------------------------------------------------------- storage

def test_storage_refuses_traversal(tmp_path):
    storage = PrivateStorage(tmp_path / "root")
    for key in ("../x", "/etc/passwd", "a/../../x", "a\x00b"):
        with pytest.raises(StorageError):
            storage.path_for(key)
    with pytest.raises(StorageError):
        storage.build_key("prj_1", "mesh", "ast_1", "g/lb")


def test_receive_enforces_size_limit(tmp_path):
    import io
    storage = PrivateStorage(tmp_path / "root")
    with pytest.raises(StorageError):
        storage.receive(io.BytesIO(b"x" * 2048), max_bytes=1024)
    assert not list((tmp_path / "root" / ".work").iterdir())  # no partial file left


def test_safe_extract_rejects_traversal(tmp_path):
    archive = tmp_path / "evil.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("../../escaped.txt", "x")
    with pytest.raises(ProviderError):
        safe_extract_zip(archive, tmp_path / "out")
    assert not (tmp_path / "escaped.txt").exists()


def test_safe_extract_limits_size(tmp_path):
    archive = tmp_path / "big.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("a.bin", b"\0" * 100_000)
    with pytest.raises(ProviderError):
        safe_extract_zip(archive, tmp_path / "out", max_total_bytes=10_000)


def test_identify_model_file(tmp_path):
    glb = tmp_path / "a.bin"
    glb.write_bytes(b"glTF\x02\x00\x00\x00" + b"\0" * 20)
    assert identify_model_file(glb)[2] == "glb"
    html = tmp_path / "b.bin"
    html.write_bytes(b"<html><script>")
    with pytest.raises(ProviderError):
        identify_model_file(html)


# ----------------------------------------------------------------- catalog

def test_catalog_models_exist_and_are_glb():
    from pathlib import Path
    from services.reality.catalog import CATALOG_MODELS, FURNITURE, MODEL_BASE_URL, public_catalog
    root = Path(__file__).resolve().parents[2]
    assert set(CATALOG_MODELS) <= set(FURNITURE)
    for item in public_catalog()["furniture"]:
        if item["model_url"] is None:
            continue
        assert item["model_url"].startswith(MODEL_BASE_URL)
        path = root / item["model_url"].lstrip("/")
        assert path.read_bytes()[:4] == b"glTF", path
    assert (root / "static/reality/models/kenney-furniture/License.txt").read_text().find("CC0") >= 0
