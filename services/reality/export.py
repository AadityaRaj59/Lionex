"""Scene export bundle.

Produces a zip containing:
  scene.json      the current revision's scene document
  manifest.json   project, revision, export time, file list with SHA-256
  assets/<id>.<ext>  3D files referenced by the scene (meshes, splats, models)

The browser can also export a GLB of the proxy scene client-side; this
server bundle is the lossless, re-importable format used by Unity.
"""

import hashlib
import json
import zipfile
from datetime import datetime, timezone

from services.reality import store
from services.reality.storage import new_public_id

EXPORTABLE_KINDS = ("mesh", "gaussian_splat", "object_model")
MAX_EXPORT_BYTES = 4 * 1024 ** 3


def referenced_asset_ids(scene):
    ids = {scene["environment"].get("mesh_asset_id"), scene["environment"].get("splat_asset_id")}
    ids |= {o.get("asset_id") for o in scene["objects"]}
    return {i for i in ids if i}


def build_export(conn, storage, project, revision):
    scene = revision["scene"]
    wanted = referenced_asset_ids(scene)
    assets = [a for a in store.list_assets(conn, project["id"], kinds=EXPORTABLE_KINDS)
              if a["public_id"] in wanted]

    export_public_id = new_public_id("ast")
    key = storage.build_key(project["public_id"], "export", export_public_id, "zip")
    path = storage.path_for(key)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)

    manifest = {
        "format": "lionex.reality.export",
        "format_version": 1,
        "project": {"id": project["public_id"], "title": project["title"],
                    "space_type": project["space_type"]},
        "revision": {"number": revision["revision_number"], "id": revision["id"]},
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "measurements_verified": bool(scene["space"].get("dimensions")),
        "files": [],
    }
    temp = path.with_suffix(".partial")
    try:
        with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
            bundle.writestr("scene.json", json.dumps(scene, indent=2))
            for asset in assets:
                extension = asset["storage_key"].rsplit(".", 1)[-1]
                arcname = f"assets/{asset['public_id']}.{extension}"
                bundle.write(storage.path_for(asset["storage_key"]), arcname)
                manifest["files"].append({"path": arcname, "kind": asset["kind"],
                                          "sha256": asset["sha256"], "bytes": asset["file_size"]})
            bundle.writestr("manifest.json", json.dumps(manifest, indent=2))
        size = temp.stat().st_size
        if size > MAX_EXPORT_BYTES:
            raise ValueError("Export is larger than the allowed size.")
        temp.replace(path)
    except BaseException:
        temp.unlink(missing_ok=True)
        raise

    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return store.add_asset(
        conn, project["id"], project["owner"], "export", key, "application/zip", size,
        digest.hexdigest(), original_name=f"{project['title'][:60]}-rev{revision['revision_number']}.zip",
        public_id=export_public_id, metadata={"revision": revision["revision_number"]},
    )
