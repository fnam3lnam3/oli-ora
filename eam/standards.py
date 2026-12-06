"""Standard metric registry and the logging and reporting plan generated from it.

`eam init` writes this plan into every new organization, so adopters start collecting the same
measures on the same cadence and results can be pooled for research. `eam plan` regenerates it
for an existing org chart; `eam coverage` checks telemetry against it.
"""

from __future__ import annotations

from collections import defaultdict
from importlib import resources

import yaml

from eam.telemetry import EVENT_FIELDS

_REG = resources.files("eam") / "standards" / "metrics.yaml"


def registry() -> dict:
    reg = yaml.safe_load(_REG.read_text(encoding="utf-8"))
    problems = check_registry(reg)
    if problems:
        raise ValueError("invalid metric registry: " + "; ".join(problems))
    return reg


def check_registry(reg: dict) -> list[str]:
    """Every metric must cite real telemetry events, cadences and audiences; reports real metrics."""
    out: list[str] = []
    ids = [m["id"] for m in reg["metrics"]]
    if len(ids) != len(set(ids)):
        out.append("duplicate metric ids")
    for m in reg["metrics"]:
        for e in m["events"]:
            if e not in EVENT_FIELDS:
                out.append(f"{m['id']}: unknown event {e}")
        if m["cadence"] not in reg["cadences"]:
            out.append(f"{m['id']}: bad cadence")
        for a in m["audience"]:
            if a not in reg["audiences"]:
                out.append(f"{m['id']}: bad audience {a}")
    for r in reg["reports"]:
        for mid in r["metrics"]:
            if mid not in ids:
                out.append(f"report {r['id']}: unknown metric {mid}")
    for layer_events in reg["required_events"].values():
        for e in layer_events:
            if e not in EVENT_FIELDS:
                out.append(f"required_events: unknown event {e}")
    return out


def plan(org) -> dict:
    """Logging and reporting plan for an OrgChart: who must emit what, who owns which report."""
    reg = registry()
    req = reg["required_events"]
    per_agent = {}
    # Planned and on-hold agents are not expected to emit; requiring it would raise permanent false alarms.
    for a in org.agents():
        if a.status in {"planned", "on_hold"}:
            continue
        events = set(req["all_agents"]) | set(req.get(a.layer, []))
        per_agent[a.id] = sorted(events)
    owners = {}
    for layer in {r["owner_layer"] for r in reg["reports"]}:
        owners[layer] = [m.id for m in org.members.values()
                         if m.layer == layer and m.status not in {"planned", "on_hold"}]
    principals = [m.id for m in org.by_layer("principal")]
    reports = []
    for r in reg["reports"]:
        own = owners.get(r["owner_layer"], [])
        # An organization with no agent in the owning layer falls back to the principal, so no report is orphaned.
        # Independence caveat: a principal-owned weekly or monthly report is not assurance-independent.
        reports.append({**r, "owners": own or principals, "fallback_owner": not own})
    return {
        "registry_version": reg["version"],
        "organization": org.name,
        "emit_rule": reg["emit_rule"],
        "retention": reg["retention"],
        "events_required_per_agent": per_agent,
        "metrics": reg["metrics"],
        "reports": reports,
        "unowned_reports": [r["id"] for r in reports if not r["owners"]],
    }


def cadence_markdown(p: dict) -> str:
    lines = [f"# Reporting cadence: {p['organization']}", "",
             "Generated from the EAM metric registry. Do not edit by hand; run `eam plan`.", "",
             f"Emit rule: {p['emit_rule']}", ""]
    for cad in ("daily", "weekly", "monthly", "quarterly"):
        rs = [r for r in p["reports"] if r["cadence"] == cad]
        if not rs:
            continue
        lines += [f"## {cad.capitalize()}", ""]
        for r in rs:
            owner = ", ".join(r["owners"]) or "UNASSIGNED"
            lines.append(f"- **{r['name']}** (owner: {owner}; to: {r['audience']}). {r['delivery']}.")
            if r["metrics"]:
                lines.append(f"  Metrics: {', '.join(r['metrics'])}.")
        lines.append("")
    lines += ["## Events each agent must emit", ""]
    for a, ev in p["events_required_per_agent"].items():
        lines.append(f"- {a}: {', '.join(ev)}")
    return "\n".join(lines) + "\n"


def coverage(p: dict, events: list[dict]) -> dict:
    """Which required event types each agent has not emitted in the supplied telemetry."""
    seen: dict[str, set] = defaultdict(set)
    for e in events:
        seen[e["agent"]].add(e["type"])
    missing = {a: sorted(set(req) - seen.get(a, set())) for a, req in p["events_required_per_agent"].items()}
    return {a: m for a, m in missing.items() if m}
