"""AI interior designer: natural language -> validated scene operations.

The language model (the existing Lionex gateway, ai.inference.ask_ai) only
*proposes* a JSON plan. The plan is parsed as data, restricted to
scene.AI_ALLOWED_OPS, and dry-run against the current scene. Nothing is
applied here: the user reviews the proposal and applies it, which creates a
normal revision that can be undone.

If the model is unreachable or returns an unusable plan, the caller gets an
error. There is no canned fallback that would pretend the AI responded.
"""

import json
import re

from services.reality import scene as scene_ops
from services.reality.catalog import FURNITURE, MATERIALS

MAX_PROMPT_CHARS = 1000


class RedesignError(Exception):
    """status: 422 for a bad request or rejected plan, 502 when the AI is unavailable."""

    def __init__(self, message, status=422):
        self.status = status
        super().__init__(message)


def _scene_brief(scene):
    dims = scene["space"].get("dimensions")
    objects = [
        {"id": o["id"], "name": o["name"], "category": o["category"],
         "position": [round(v, 2) for v in o["transform"]["position"]],
         "rotation_deg": [round(v, 1) for v in o["transform"]["rotation_deg"]],
         "size": o.get("size"), "material": o.get("material"), "locked": o.get("locked", False)}
        for o in scene["objects"][:150]
    ]
    lights = [{"id": l["id"], "type": l["type"], "name": l["name"], "intensity": l["intensity"]}
              for l in scene["lights"]]
    return {
        "space_type": scene["space"]["type"],
        "measured_dimensions": dims,
        "environment": scene["environment"]["representation"],
        "surfaces": scene["surfaces"],
        "objects": objects,
        "lights": lights,
        "custom_materials": sorted(scene["materials"]),
    }


SYSTEM_PROMPT = """You are the Lionex Reality interior design planner.
Convert the user's request into a JSON plan of scene operations. Reply with
ONE JSON object and nothing else:
{"summary": "<one sentence describing the change>", "operations": [ ... ]}

Coordinates are metres, Y is up, the floor is y = 0. Rotation is degrees.
Allowed operations (use only these keys):
- {"op":"add_object","catalog_id":<furniture id>,"position":[x,0,z],"rotation_deg":[0,y,0],"material":<material id>,"name":<optional>}
- {"op":"remove_object","id":<object id>}
- {"op":"transform_object","id":<object id>,"position":[x,y,z],"rotation_deg":[x,y,z],"scale":[x,y,z]}
- {"op":"replace_object","id":<object id>,"catalog_id":<furniture id>,"material":<material id>}
- {"op":"set_object_material","id":<object id>,"material":<material id>}
- {"op":"set_surface_material","surface":"floor"|"walls"|"ceiling","material":<material id>}
- {"op":"upsert_material","id":<new lowercase id>,"name":<text>,"color":"#RRGGBB","roughness":0-1,"metalness":0-1}
- {"op":"add_light","type":"point"|"spot"|"directional"|"ambient","name":<text>,"color":"#RRGGBB","intensity":<0-50>,"position":[x,y,z]}
- {"op":"update_light","id":<light id>,"intensity":<number>,"color":"#RRGGBB"}
- {"op":"remove_light","id":<light id>}

Rules:
- Use only furniture ids and material ids from the lists provided, or
  materials you define first with upsert_material.
- Never edit objects marked locked.
- Do not claim or invent room measurements. If measured_dimensions is null,
  place items near the origin with sensible spacing and say the layout is
  approximate in the summary.
- At most 40 operations."""


def build_messages(prompt, scene):
    context = {
        "furniture_ids": {k: v[0] for k, v in FURNITURE.items()},
        "material_ids": {k: v[0] for k, v in MATERIALS.items()},
        "scene": _scene_brief(scene),
    }
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": "CONTEXT:\n" + json.dumps(context, separators=(",", ":"))
                                    + "\n\nREQUEST:\n" + prompt},
    ]


_FENCE = re.compile(r"```(?:json)?\s*(\{.*\})\s*```", re.DOTALL)


def parse_plan(text):
    if not isinstance(text, str) or not text.strip():
        raise RedesignError("The AI returned an empty response.")
    match = _FENCE.search(text)
    candidate = match.group(1) if match else text[text.find("{"): text.rfind("}") + 1]
    try:
        plan = json.loads(candidate)
    except (json.JSONDecodeError, ValueError):
        raise RedesignError("The AI response was not a valid plan.")
    if not isinstance(plan, dict) or not isinstance(plan.get("operations"), list):
        raise RedesignError("The AI response did not contain operations.")
    summary = plan.get("summary") if isinstance(plan.get("summary"), str) else ""
    return summary[:300], plan["operations"][:40]


def propose(prompt, scene, context, ask):
    """Return {"summary", "operations", "preview_summary"} or raise.

    `ask` is the LLM call (messages -> text); injected for testability.
    """
    prompt = (prompt or "").strip()
    if not prompt:
        raise RedesignError("Describe the change you want.")
    if len(prompt) > MAX_PROMPT_CHARS:
        raise RedesignError(f"Keep the request under {MAX_PROMPT_CHARS} characters.")
    try:
        text = ask(build_messages(prompt, scene))
    except Exception as error:  # the gateway raises RuntimeError on outages
        raise RedesignError("The AI designer is unavailable right now.", 502) from error
    try:
        summary, operations = parse_plan(text)
    except RedesignError as error:
        raise RedesignError(str(error), 502) from None
    try:
        preview, _ = scene_ops.apply_operations(scene, operations, context, scene_ops.AI_ALLOWED_OPS)
    except scene_ops.SceneValidationError as error:
        raise RedesignError(f"The AI plan was rejected by validation: {error}")
    return {"summary": summary, "operations": operations,
            "preview_summary": scene_ops.summarize(preview)}
