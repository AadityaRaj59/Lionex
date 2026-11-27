"""Lionex Reality scene document and validated scene operations.

A scene is plain JSON (stored in reality_scene_revisions.scene). It is only
ever changed by applying a list of operations from a closed set. Each
operation is validated structurally and semantically before anything is
applied; a batch is all-or-nothing and never mutates its input.

Operations are data, never code: there is no path, URL, script or file
reference in an operation other than ids of assets that already belong to
the project.
"""

import copy
import math
import re
import secrets

from services.reality.catalog import furniture_item, material_preset

SCHEMA = "lionex.reality.scene"
VERSION = 1

LIMITS = {"objects": 2000, "lights": 64, "materials": 256, "ops_per_batch": 200}
POSITION_LIMIT = 500.0
SCALE_RANGE = (0.01, 100.0)
SIZE_RANGE = (0.005, 200.0)
INTENSITY_RANGE = (0.0, 1000.0)
SURFACES = ("floor", "walls", "ceiling")
LIGHT_TYPES = ("ambient", "directional", "point", "spot")
REPRESENTATIONS = ("none", "mesh", "gaussian_splat", "hybrid")

_ID = {
    "object": re.compile(r"^obj_[A-Za-z0-9]{4,32}$"),
    "light": re.compile(r"^lgt_[A-Za-z0-9]{4,32}$"),
    "material": re.compile(r"^[a-z][a-z0-9_]{1,40}$"),
}
_ASSET_ID = re.compile(r"^ast_[A-Za-z0-9]{4,40}$")
_CATALOG_ID = re.compile(r"^[a-z][a-z0-9_]{1,40}$")
_COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")

# Operations an AI-generated plan may use. Dimensions of the space are
# deliberately excluded: the AI must never invent measurements.
AI_ALLOWED_OPS = frozenset({
    "add_object", "remove_object", "transform_object", "replace_object",
    "rename_object", "set_object_material", "upsert_material",
    "set_surface_material", "add_light", "update_light", "remove_light",
})


class SceneValidationError(ValueError):
    def __init__(self, message, index=None):
        self.index = index
        super().__init__(message if index is None else f"Operation {index + 1}: {message}")


def new_scene(space_type="other"):
    return {
        "schema": SCHEMA,
        "version": VERSION,
        "units": "meters",
        "space": {"type": space_type, "dimensions": None},
        "environment": {"representation": "none", "mesh_asset_id": None,
                        "splat_asset_id": None, "source_job_id": None},
        "surfaces": {s: {"material": None} for s in SURFACES},
        "materials": {},
        "objects": [],
        "lights": [
            {"id": "lgt_ambient0", "name": "Ambient", "type": "ambient",
             "color": "#FFFFFF", "intensity": 0.6, "position": [0, 0, 0]},
            {"id": "lgt_sun00001", "name": "Key light", "type": "directional",
             "color": "#FFF4E5", "intensity": 1.2, "position": [4, 8, 3]},
        ],
    }


def _new_id(kind):
    prefix = {"object": "obj_", "light": "lgt_"}[kind]
    return prefix + secrets.token_hex(6)


# ------------------------------------------------------------ primitives

def _text(value, field, max_len=80, required=True):
    if value is None and not required:
        return None
    if not isinstance(value, str):
        raise SceneValidationError(f"'{field}' must be text")
    value = _CONTROL.sub("", value).strip()
    if required and not value:
        raise SceneValidationError(f"'{field}' must not be empty")
    if len(value) > max_len:
        raise SceneValidationError(f"'{field}' is longer than {max_len} characters")
    return value


def _number(value, field, low, high):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise SceneValidationError(f"'{field}' must be a finite number")
    if not low <= value <= high:
        raise SceneValidationError(f"'{field}' must be between {low} and {high}")
    return float(value)


def _vec3(value, field, low, high):
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        raise SceneValidationError(f"'{field}' must be a list of 3 numbers")
    return [_number(v, f"{field}[{i}]", low, high) for i, v in enumerate(value)]


def _color(value, field="color"):
    if not isinstance(value, str) or not _COLOR.match(value):
        raise SceneValidationError(f"'{field}' must be a #RRGGBB colour")
    return value.upper()


def _match(pattern_kind, value, field):
    pattern = _ID[pattern_kind]
    if not isinstance(value, str) or not pattern.match(value):
        raise SceneValidationError(f"'{field}' is not a valid {pattern_kind} id")
    return value


def _only(payload, allowed, op):
    if not isinstance(payload, dict):
        raise SceneValidationError(f"'{op}' needs an object payload")
    unknown = set(payload) - set(allowed)
    if unknown:
        raise SceneValidationError(f"'{op}' does not accept: {', '.join(sorted(unknown))}")


# --------------------------------------------------------------- lookups

def _find(items, item_id, kind):
    for index, item in enumerate(items):
        if item["id"] == item_id:
            return index, item
    raise SceneValidationError(f"{kind} '{item_id}' does not exist in the scene")


def _check_material(scene, material_id, field="material"):
    if material_id is None:
        return None
    if not isinstance(material_id, str) or not _ID["material"].match(material_id):
        raise SceneValidationError(f"'{field}' is not a valid material id")
    if material_id in scene["materials"]:
        return material_id
    preset = material_preset(material_id)
    if preset is None:
        raise SceneValidationError(f"material '{material_id}' is not defined and is not a catalog preset")
    if len(scene["materials"]) >= LIMITS["materials"]:
        raise SceneValidationError("too many materials")
    scene["materials"][material_id] = preset  # auto-register catalog preset
    return material_id


def _check_asset(value, context, field="asset_id"):
    if value is None:
        return None
    if not isinstance(value, str) or not _ASSET_ID.match(value):
        raise SceneValidationError(f"'{field}' is not a valid asset id")
    if value not in context.get("object_asset_ids", set()):
        raise SceneValidationError(f"asset '{value}' is not a 3D model in this project")
    return value


# -------------------------------------------------------------- operations

def _op_add_object(scene, p, ctx):
    _only(p, {"op", "id", "catalog_id", "asset_id", "name", "category",
              "position", "rotation_deg", "scale", "size", "material"}, "add_object")
    if len(scene["objects"]) >= LIMITS["objects"]:
        raise SceneValidationError("too many objects")
    catalog = None
    if p.get("catalog_id") is not None:
        if not isinstance(p["catalog_id"], str) or not _CATALOG_ID.match(p["catalog_id"]):
            raise SceneValidationError("'catalog_id' is invalid")
        catalog = furniture_item(p["catalog_id"])
        if catalog is None:
            raise SceneValidationError(f"catalog item '{p['catalog_id']}' does not exist")
    asset_id = _check_asset(p.get("asset_id"), ctx)
    if catalog is None and asset_id is None:
        raise SceneValidationError("add_object needs a 'catalog_id' or an 'asset_id'")

    object_id = p.get("id")
    if object_id is None:
        object_id = _new_id("object")
    else:
        _match("object", object_id, "id")
        if any(o["id"] == object_id for o in scene["objects"]):
            raise SceneValidationError(f"object id '{object_id}' already exists")

    size = p.get("size", catalog["size"] if catalog else None)
    obj = {
        "id": object_id,
        "name": _text(p.get("name") or (catalog["name"] if catalog else "Object"), "name"),
        "category": _text(p.get("category") or (catalog["category"] if catalog else "object"), "category", 40),
        "catalog_id": catalog["catalog_id"] if catalog else None,
        "asset_id": asset_id,
        "transform": {
            "position": _vec3(p.get("position", [0, 0, 0]), "position", -POSITION_LIMIT, POSITION_LIMIT),
            "rotation_deg": _vec3(p.get("rotation_deg", [0, 0, 0]), "rotation_deg", -360, 360),
            "scale": _vec3(p.get("scale", [1, 1, 1]), "scale", *SCALE_RANGE),
        },
        "size": _vec3(size, "size", *SIZE_RANGE) if size is not None else None,
        "size_source": "catalog" if (catalog and "size" not in p) else ("user" if "size" in p else None),
        "material": _check_material(scene, p.get("material", catalog["material"] if catalog else None)),
        "locked": False,
    }
    scene["objects"].append(obj)
    return {"added_object": object_id}


def _editable(scene, object_id):
    _match("object", object_id, "id")
    index, obj = _find(scene["objects"], object_id, "object")
    if obj.get("locked"):
        raise SceneValidationError(f"object '{object_id}' is locked")
    return index, obj


def _op_remove_object(scene, p, ctx):
    _only(p, {"op", "id"}, "remove_object")
    index, _ = _editable(scene, p.get("id"))
    scene["objects"].pop(index)


def _op_transform_object(scene, p, ctx):
    _only(p, {"op", "id", "position", "rotation_deg", "scale"}, "transform_object")
    _, obj = _editable(scene, p.get("id"))
    if not any(k in p for k in ("position", "rotation_deg", "scale")):
        raise SceneValidationError("transform_object needs position, rotation_deg or scale")
    t = obj["transform"]
    if "position" in p:
        t["position"] = _vec3(p["position"], "position", -POSITION_LIMIT, POSITION_LIMIT)
    if "rotation_deg" in p:
        t["rotation_deg"] = _vec3(p["rotation_deg"], "rotation_deg", -360, 360)
    if "scale" in p:
        t["scale"] = _vec3(p["scale"], "scale", *SCALE_RANGE)


def _op_replace_object(scene, p, ctx):
    _only(p, {"op", "id", "catalog_id", "asset_id", "name", "material"}, "replace_object")
    index, old = _editable(scene, p.get("id"))
    if p.get("catalog_id") is None and p.get("asset_id") is None:
        raise SceneValidationError("replace_object needs a 'catalog_id' or an 'asset_id'")
    replacement = {"op": "add_object",
                   "position": old["transform"]["position"],
                   "rotation_deg": old["transform"]["rotation_deg"],
                   "scale": old["transform"]["scale"]}
    for key in ("catalog_id", "asset_id", "name", "material"):
        if key in p:
            replacement[key] = p[key]
    # Build the replacement in an empty scratch list that shares the
    # material table, so catalog presets still register on the real scene.
    temp = {"objects": [], "materials": scene["materials"]}
    _op_add_object(temp, replacement, ctx)
    new_obj = temp["objects"][0]
    new_obj["id"] = old["id"]  # keep identity so selections/undo stay stable
    scene["objects"][index] = new_obj


def _op_rename_object(scene, p, ctx):
    _only(p, {"op", "id", "name"}, "rename_object")
    _, obj = _editable(scene, p.get("id"))
    obj["name"] = _text(p.get("name"), "name")


def _op_set_object_material(scene, p, ctx):
    _only(p, {"op", "id", "material"}, "set_object_material")
    _, obj = _editable(scene, p.get("id"))
    obj["material"] = _check_material(scene, p.get("material"))


def _op_lock_object(scene, p, ctx):
    _only(p, {"op", "id", "locked"}, "lock_object")
    _match("object", p.get("id"), "id")
    _, obj = _find(scene["objects"], p["id"], "object")
    if not isinstance(p.get("locked"), bool):
        raise SceneValidationError("'locked' must be true or false")
    obj["locked"] = p["locked"]


def _op_upsert_material(scene, p, ctx):
    _only(p, {"op", "id", "name", "color", "roughness", "metalness", "preset"}, "upsert_material")
    material_id = p.get("id")
    if not isinstance(material_id, str) or not _ID["material"].match(material_id):
        raise SceneValidationError("'id' is not a valid material id")
    base = scene["materials"].get(material_id)
    if base is None:
        if len(scene["materials"]) >= LIMITS["materials"]:
            raise SceneValidationError("too many materials")
        preset_id = p.get("preset")
        base = material_preset(preset_id) if preset_id else None
        if preset_id and base is None:
            raise SceneValidationError(f"preset '{preset_id}' does not exist")
        base = base or {"name": material_id, "color": "#CCCCCC", "roughness": 0.6, "metalness": 0.0, "preset": None}
    material = dict(base)
    if "name" in p:
        material["name"] = _text(p["name"], "name")
    if "color" in p:
        material["color"] = _color(p["color"])
    if "roughness" in p:
        material["roughness"] = _number(p["roughness"], "roughness", 0, 1)
    if "metalness" in p:
        material["metalness"] = _number(p["metalness"], "metalness", 0, 1)
    scene["materials"][material_id] = material


def _op_set_surface_material(scene, p, ctx):
    _only(p, {"op", "surface", "material"}, "set_surface_material")
    if p.get("surface") not in SURFACES:
        raise SceneValidationError(f"'surface' must be one of {', '.join(SURFACES)}")
    scene["surfaces"][p["surface"]]["material"] = _check_material(scene, p.get("material"))


_LIGHT_FIELDS = {"name", "type", "color", "intensity", "position", "target", "range", "angle_deg"}


def _apply_light_fields(light, p):
    if "name" in p:
        light["name"] = _text(p["name"], "name")
    if "type" in p:
        if p["type"] not in LIGHT_TYPES:
            raise SceneValidationError(f"'type' must be one of {', '.join(LIGHT_TYPES)}")
        light["type"] = p["type"]
    if "color" in p:
        light["color"] = _color(p["color"])
    if "intensity" in p:
        light["intensity"] = _number(p["intensity"], "intensity", *INTENSITY_RANGE)
    if "position" in p:
        light["position"] = _vec3(p["position"], "position", -POSITION_LIMIT, POSITION_LIMIT)
    if "target" in p:
        light["target"] = _vec3(p["target"], "target", -POSITION_LIMIT, POSITION_LIMIT)
    if "range" in p:
        light["range"] = _number(p["range"], "range", 0, 1000)
    if "angle_deg" in p:
        light["angle_deg"] = _number(p["angle_deg"], "angle_deg", 1, 179)


def _op_add_light(scene, p, ctx):
    _only(p, {"op", "id"} | _LIGHT_FIELDS, "add_light")
    if len(scene["lights"]) >= LIMITS["lights"]:
        raise SceneValidationError("too many lights")
    light_id = p.get("id") or _new_id("light")
    _match("light", light_id, "id")
    if any(l["id"] == light_id for l in scene["lights"]):
        raise SceneValidationError(f"light id '{light_id}' already exists")
    if p.get("type") not in LIGHT_TYPES:
        raise SceneValidationError(f"'type' must be one of {', '.join(LIGHT_TYPES)}")
    light = {"id": light_id, "name": "Light", "type": p["type"], "color": "#FFFFFF",
             "intensity": 1.0, "position": [0.0, 2.5, 0.0]}
    _apply_light_fields(light, p)
    scene["lights"].append(light)
    return {"added_light": light_id}


def _op_update_light(scene, p, ctx):
    _only(p, {"op", "id"} | _LIGHT_FIELDS, "update_light")
    _match("light", p.get("id"), "id")
    _, light = _find(scene["lights"], p["id"], "light")
    _apply_light_fields(light, p)


def _op_remove_light(scene, p, ctx):
    _only(p, {"op", "id"}, "remove_light")
    _match("light", p.get("id"), "id")
    index, _ = _find(scene["lights"], p["id"], "light")
    scene["lights"].pop(index)


def _op_set_space_dimensions(scene, p, ctx):
    """User-entered measurements only (AI plans may not use this)."""
    _only(p, {"op", "width", "depth", "height"}, "set_space_dimensions")
    scene["space"]["dimensions"] = {
        "width": _number(p.get("width"), "width", 0.5, 500),
        "depth": _number(p.get("depth"), "depth", 0.5, 500),
        "height": _number(p.get("height"), "height", 1.5, 100),
        "source": "user",
    }


OPERATIONS = {
    "add_object": _op_add_object,
    "remove_object": _op_remove_object,
    "transform_object": _op_transform_object,
    "replace_object": _op_replace_object,
    "rename_object": _op_rename_object,
    "set_object_material": _op_set_object_material,
    "lock_object": _op_lock_object,
    "upsert_material": _op_upsert_material,
    "set_surface_material": _op_set_surface_material,
    "add_light": _op_add_light,
    "update_light": _op_update_light,
    "remove_light": _op_remove_light,
    "set_space_dimensions": _op_set_space_dimensions,
}


def apply_operations(scene, operations, context=None, allowed=None):
    """Validate and apply a batch of operations.

    Returns (new_scene, results). Raises SceneValidationError and leaves the
    input scene untouched if any operation is invalid.
    """
    context = context or {}
    if not isinstance(operations, list) or not operations:
        raise SceneValidationError("'operations' must be a non-empty list")
    if len(operations) > LIMITS["ops_per_batch"]:
        raise SceneValidationError(f"at most {LIMITS['ops_per_batch']} operations per request")
    working = copy.deepcopy(scene)
    results = []
    for index, operation in enumerate(operations):
        if not isinstance(operation, dict):
            raise SceneValidationError("must be an object", index)
        name = operation.get("op")
        handler = OPERATIONS.get(name)
        if handler is None or (allowed is not None and name not in allowed):
            raise SceneValidationError(f"operation '{name}' is not allowed", index)
        try:
            results.append(handler(working, operation, context) or {})
        except SceneValidationError as error:
            if error.index is not None:
                raise
            raise SceneValidationError(str(error), index) from None
    return working, results


def set_environment(scene, representation, mesh_asset_id=None, splat_asset_id=None, source_job_id=None):
    """Attach a reconstructed environment (server-side only, never from clients)."""
    if representation not in REPRESENTATIONS:
        raise SceneValidationError("invalid representation")
    updated = copy.deepcopy(scene)
    updated["environment"] = {"representation": representation, "mesh_asset_id": mesh_asset_id,
                              "splat_asset_id": splat_asset_id, "source_job_id": source_job_id}
    return updated


def summarize(scene):
    return {
        "objects": len(scene.get("objects", [])),
        "lights": len(scene.get("lights", [])),
        "materials": len(scene.get("materials", {})),
        "environment": scene.get("environment", {}).get("representation", "none"),
        "measured": bool(scene.get("space", {}).get("dimensions")),
    }
