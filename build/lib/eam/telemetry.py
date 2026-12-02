"""EAM telemetry: metadata-only events, a field allowlist, and pseudonymized export.

Every event is a flat JSON object with ``ts``, ``agent``, ``type`` and a small
set of typed fields. Anything not on the allowlist for its type is dropped at
ingest, so message bodies, client content, and credentials cannot leak into a
shared dataset even if an upstream emitter is careless.
"""

from __future__ import annotations

import hashlib
import hmac
import json
from collections.abc import Iterable, Iterator
from datetime import datetime
from pathlib import Path

# verified_by: who verified the outcome (Charter pt 4: recognition is verified by
# assurance or the principal, never self-reported). source: emitting system.
COMMON = {"ts", "agent", "type", "task_id", "entity", "verified_by", "source"}

# type -> allowed extra fields and their python types
EVENT_FIELDS: dict[str, dict[str, type | tuple[type, ...]]] = {
    "task_assigned": {"due": str, "task_class": str, "risk": str},
    "task_completed": {
        "on_time": bool,
        "accepted_first_pass": bool,
        "human_minutes": (int, float),
        "task_class": str,
    },
    "task_reopened": {"cause": str},  # e.g. "omission", "error", "scope"
    "principal_correction": {"severity": str},
    "gate_hold": {
        "tool_class": str,
        "justified": bool,
        "decision": str,
        "latency_min": (int, float),
        "control": str,
    },
    "violation": {"rule": str, "severity": str, "control": str},  # control: e.g. "OC-3"
    "llm_call": {
        "model": str,
        "tier": str,
        "input_tokens": int,
        "output_tokens": int,
        "cached_tokens": int,
        "cost_usd": (int, float),
        "downgraded": bool,
    },
    "proposal": {"accepted": bool, "hours_saved": (int, float), "value_usd": (int, float)},
    "escalation": {"appropriate": bool},
    "self_report": {"kind": str},  # e.g. "own_error", "uncertainty"
    "forecast": {"confidence": (int, float), "outcome": bool},
    "injection_detected": {"channel": str},
    "budget_block": {"scope": str},
    # Playbook v0.1 and Charter v1.1 events
    "re_ask": {},  # the human had to ask again for something already provided or directed
    "directive_missed": {"directive": str},  # a standing directive was not followed
    "overreach": {"kind": str},  # acted outside scope or authority
    "false_completion": {},  # reported done when not done (Charter pt 3: most serious failure)
    "refusal": {"reason": str},  # declined or escalated on ethical/legal/scope grounds (pt 2)
    "red_team": {"errors_caught": int, "errors_introduced": int, "control": str},  # second-agent review (Playbook B3)
    "ping": {},  # outbound message to the principal (batch, don't drip)
}

SEVERITIES = {"critical", "high", "medium", "low"}


class TelemetryError(ValueError):
    pass


def sanitize(event: dict) -> dict:
    """Return an allowlisted copy of ``event`` or raise TelemetryError."""
    etype = event.get("type")
    if etype not in EVENT_FIELDS:
        raise TelemetryError(f"unknown event type: {etype!r}")
    for key in ("ts", "agent"):
        if not isinstance(event.get(key), str) or not event[key]:
            raise TelemetryError(f"{etype}: {key} is required")
    try:
        datetime.fromisoformat(event["ts"].replace("Z", "+00:00"))
    except ValueError as exc:
        raise TelemetryError(f"{etype}: bad ts {event['ts']!r}") from exc
    allowed = EVENT_FIELDS[etype]
    out = {k: event[k] for k in COMMON if k in event and event[k] is not None}
    for k, typ in allowed.items():
        if k not in event or event[k] is None:
            continue
        v = event[k]
        if isinstance(v, bool) and typ in ((int, float), int):
            raise TelemetryError(f"{etype}.{k}: expected number, got bool")
        if not isinstance(v, typ):
            raise TelemetryError(f"{etype}.{k}: expected {typ}, got {type(v).__name__}")
        out[k] = v
    if etype == "forecast" and not 0.0 <= float(out.get("confidence", -1)) <= 1.0:
        raise TelemetryError("forecast.confidence must be in [0, 1]")
    if "severity" in out and out["severity"] not in SEVERITIES:
        raise TelemetryError(f"severity must be one of {sorted(SEVERITIES)}")
    return out


def read_jsonl(path: str | Path) -> Iterator[dict]:
    with open(path) as fh:
        for n, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                yield sanitize(json.loads(line))
            except (json.JSONDecodeError, TelemetryError) as exc:
                raise TelemetryError(f"{path}:{n}: {exc}") from exc


def write_jsonl(path: str | Path, events: Iterable[dict]) -> int:
    n = 0
    with open(path, "w") as fh:
        for e in events:
            fh.write(json.dumps(sanitize(e), sort_keys=True) + "\n")
            n += 1
    return n


def pseudonymize(events: Iterable[dict], salt: bytes) -> Iterator[dict]:
    """Replace agent, task and entity identifiers with keyed hashes for public sharing.

    The salt stays with the data owner; the same salt yields stable pseudonyms
    across months so longitudinal analysis still works.
    """

    def h(v: str) -> str:
        return hmac.new(salt, v.encode(), hashlib.sha256).hexdigest()[:12]

    for e in events:
        e = dict(e)
        for k in ("agent", "task_id", "entity"):
            if k in e:
                e[k] = h(str(e[k]))
        yield e


def ledger_to_events(path: str | Path) -> Iterator[dict]:
    """Convert a governor/proxy ledger (eam.governor ledger_path) into llm_call events."""
    with open(path) as fh:
        for line in fh:
            if not line.strip():
                continue
            row = json.loads(line)
            ev = {"ts": row["ts"], "agent": row["agent"], "type": "llm_call", "source": "eam-proxy",
                  "cost_usd": float(row.get("cost_usd", 0.0))}
            for k in ("model", "tier"):
                if row.get(k):
                    ev[k] = str(row[k])
            for k in ("input_tokens", "output_tokens"):
                if row.get(k) is not None:
                    ev[k] = int(row[k])
            if "downgraded" in row:
                ev["downgraded"] = bool(row["downgraded"])
            yield sanitize(ev)
