"""Regenerate schemas/*.json from the code. Run: python scripts/gen_schemas.py"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from eam.orgchart import LAYERS  # noqa: E402
from eam.telemetry import COMMON, EVENT_FIELDS, TOKEN_RE  # noqa: E402


def _js(t):
    if t is bool:
        return {"type": "boolean"}
    if t is int:
        return {"type": "integer"}
    if t is str:
        return {"type": "string", "pattern": TOKEN_RE.pattern}
    return {"type": "number"}


def telemetry() -> dict:
    variants = []
    for et, fields in EVENT_FIELDS.items():
        props = {"type": {"const": et}, "ts": {"type": "string", "format": "date-time"}}
        props.update({k: {"type": "string", "pattern": TOKEN_RE.pattern} for k in sorted(COMMON - {"type", "ts"})})
        props.update({k: _js(v) for k, v in fields.items()})
        variants.append({"type": "object", "properties": props,
                         "required": ["type", "ts", "agent"], "additionalProperties": False})
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "https://github.com/fnam3lnam3/oli-ora/blob/main/schemas/telemetry_event.schema.json",
        "title": "EAM telemetry event (metadata only)",
        "description": "One JSON object per line. additionalProperties:false prohibits content fields.",
        "oneOf": variants,
    }


def orgchart() -> dict:
    num = {"type": "number"}
    member = {
        "type": "object", "required": ["id", "name", "layer", "kind"], "additionalProperties": False,
        "properties": {
            "id": {"type": "string"}, "name": {"type": "string"},
            "layer": {"enum": list(LAYERS)}, "kind": {"enum": ["human", "agent"]},
            "reports_to": {"type": ["string", "null"]},
            "entities": {"type": "array", "items": {"type": "string"}},
            "model_tier": {"type": ["string", "null"]},
            "monthly_budget_usd": {"type": ["number", "null"]},
            "held_actions_per_day": num, "review_minutes_per_hold": num,
            "oversight_minutes_per_day": num,
            "duties": {"type": "array", "items": {"type": "string"}},
            "role": {"type": ["string", "null"]}, "namesake": {"type": ["string", "null"]},
            "family": {"type": ["string", "null"]}, "status": {"type": ["string", "null"]},
        },
    }
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "EAM org chart", "type": "object", "required": ["name", "members"],
        "properties": {"name": {"type": "string"}, "members": {"type": "array", "items": member}},
    }


def handoff_schema() -> dict:
    from eam import handoff as h

    sl = lambda cap: {"type": "array", "maxItems": cap, "items": {"type": "string", "maxLength": h.ITEM_CAP}}  # noqa: E731
    props = {
        "v": {"const": h.SCHEMA_VERSION}, "id": {"type": "string", "pattern": h.ID_RE.pattern},
        "ts": {"type": "string", "format": "date-time"},
        "session": {"type": "object", "required": ["surface", "id"], "additionalProperties": False,
                    "properties": {"surface": {"enum": list(h.SURFACES)}, "id": {"type": "string"}}},
        "kind": {"enum": list(h.KINDS)}, "status": {"enum": list(h.STATUSES)},
        "what": {"type": "string", "minLength": 1, "maxLength": h.CAPS["what"]},
        "why": {"type": "string", "minLength": 1, "maxLength": h.CAPS["why"]},
        "sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
    }
    props.update({k: sl(c) for k, c in h.LIST_CAPS.items()})
    return {"$schema": "https://json-schema.org/draft/2020-12/schema", "title": "EAM handoff entry",
            "description": "Pointers and metadata only. No secrets, client data or content.",
            "type": "object", "additionalProperties": False, "properties": props,
            "required": ["v", "id", "ts", "session", "kind", "status", "what", "why", "sha256"]}


def render() -> dict[str, str]:
    return {
        "handoff_entry.schema.json": json.dumps(handoff_schema(), indent=2) + "\n",
        "telemetry_event.schema.json": json.dumps(telemetry(), indent=2) + "\n",
        "org_chart.schema.json": json.dumps(orgchart(), indent=2) + "\n",
    }


if __name__ == "__main__":
    for name, text in render().items():
        (ROOT / "schemas" / name).write_text(text)
        print("wrote schemas/" + name)
