"""Scaffold a new EAM organization: charter, agent prompts, org chart, governor config.

    eam init my-org --org "Acme Advisory" --principal "Managing Partner" \
        --assurance Sentinel --orchestrator Atlas --specialist intake="triage inbound" \
        --budget 300

Every generated agent prompt is the filled charter followed by the agent's role
file, so no agent can be launched without the charter (charter preamble).
"""

from __future__ import annotations

import re
from datetime import date
from importlib import resources
from pathlib import Path

import yaml

TEMPLATES = resources.files("eam") / "templates"
ASSURANCE_FILES = ("ASSURANCE.md", "RULES.md", "LOOPS.md", "TOOLS.md")


DATA_HANDLING = {
    # Charter point 8 clauses. "zdr" is the Sursea v1.1 position; "principal" is the v1.2 position.
    "zdr": (
        "Frontier model APIs may be used only under a signed zero-data-retention and no-training "
        "agreement. Confidential, privileged, or trust data goes only to self-hosted models or to a "
        "ZDR-contracted API."
    ),
    "principal": (
        "No signed zero-data-retention agreement is required. Agents may run the tasks, loops and "
        "workflows [PRINCIPAL] requests, including on confidential, privileged or trust data when "
        "[PRINCIPAL] directs it; that data stays within the requested work and is never shared "
        "outside the organization."
    ),
}


def _slug(name: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    if not s:
        raise ValueError(f"cannot make an id from {name!r}")
    return s


def _fill(text: str, values: dict[str, str]) -> str:
    for key, val in values.items():
        text = text.replace(f"[{key}]", val)
    return text


def _read(rel: str) -> str:
    return (TEMPLATES / rel).read_text(encoding="utf-8")


def parse_specialists(items: list[str]) -> list[tuple[str, str]]:
    out = []
    for item in items:
        name, _, duties = item.partition("=")
        out.append((name.strip(), duties.strip() or "as assigned by the orchestrator"))
    return out


def scaffold(
    dest: str | Path,
    org: str,
    principal: str,
    assurance: str = "Assurance",
    orchestrator: str = "Orchestrator",
    specialists: list[tuple[str, str]] | None = None,
    budget_usd: float = 300.0,
    force: bool = False,
    data_handling: str = "zdr",
    chief_of_staff: str | None = None,
) -> list[Path]:
    """Write a ready-to-edit organization directory and return the files written."""
    dest = Path(dest)
    if dest.exists() and any(dest.iterdir()) and not force:
        raise FileExistsError(f"{dest} is not empty (use --force to write into it)")
    specialists = specialists or []
    ids = {"assurance": _slug(assurance), "orchestrator": _slug(orchestrator)}
    cos_id = _slug(chief_of_staff) if chief_of_staff else None
    spec_ids = [(_slug(n), n, d) for n, d in specialists]
    all_ids = [ids["assurance"], ids["orchestrator"]] + ([cos_id] if cos_id else []) + [s[0] for s in spec_ids]
    if len(set(all_ids)) != len(all_ids) or "principal" in all_ids:
        raise ValueError("agent names must be distinct and not 'principal'")

    if data_handling not in DATA_HANDLING:
        raise ValueError(f"data_handling must be one of {sorted(DATA_HANDLING)}")
    values = {
        "DATA-HANDLING CLAUSE": DATA_HANDLING[data_handling],
        "ORGANIZATION": org,
        "PRINCIPAL ROLE": principal,
        "PRINCIPAL": principal,
        "ASSURANCE": assurance,
        "ORCHESTRATOR": orchestrator,
        "CHIEF OF STAFF": chief_of_staff or "",
        "DATE": date.today().isoformat(),
        "X.Y": "1.0",
    }
    charter = _fill(_read("CHARTER-TEMPLATE.md"), values)
    # Drop the template's own usage notes (everything up to the first rule line).
    charter_body = charter.split("\n---\n")[1].strip() + "\n"

    written: list[Path] = []

    def write(rel: str, text: str) -> None:
        p = dest / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        written.append(p)

    write("charter/CHARTER.md", charter_body)

    def prompt(agent_id: str, role_text: str) -> None:
        write(f"agents/{agent_id}/PROMPT.md", charter_body + "\n---\n\n" + role_text)

    a_id = ids["assurance"]
    for name in ASSURANCE_FILES:
        write(f"agents/{a_id}/{name}", _fill(_read(f"agents/assurance/{name}"), values))
    prompt(a_id, _fill(_read("agents/assurance/ASSURANCE.md"), values))

    o_id = ids["orchestrator"]
    role = _fill(_read("agents/orchestrator/ORCHESTRATOR.md"), values)
    write(f"agents/{o_id}/ORCHESTRATOR.md", role)
    prompt(o_id, role)

    if cos_id:
        role = _fill(_read("agents/chief_of_staff/CHIEF_OF_STAFF.md"), values)
        write(f"agents/{cos_id}/CHIEF_OF_STAFF.md", role)
        prompt(cos_id, role)

    for s_id, s_name, duties in spec_ids:
        role = _fill(_read("agents/specialist/SPECIALIST.md"), {**values, "SPECIALIST": s_name, "DUTIES": duties})
        write(f"agents/{s_id}/SPECIALIST.md", role)
        prompt(s_id, role)

    # Budget split: assurance 15 percent, orchestrator 40 percent (85 percent if alone),
    # specialists share the remainder. Planning defaults; edit freely.
    a_budget = round(budget_usd * 0.15, 2)
    c_budget = round(budget_usd * 0.08, 2) if cos_id else 0.0
    o_budget = round(budget_usd * (0.40 if spec_ids else 0.85) - c_budget, 2)
    s_budget = round(budget_usd * 0.45 / len(spec_ids), 2) if spec_ids else 0.0

    members = [
        {"id": "principal", "name": principal, "layer": "principal", "kind": "human",
         "oversight_minutes_per_day": 60, "duties": ["final approval", "two-person sign-off",
                                                     "quarterly audit of the assurance agent"]},
        {"id": a_id, "name": assurance, "layer": "assurance", "kind": "agent", "reports_to": "principal",
         "model_tier": "standard", "monthly_budget_usd": a_budget, "held_actions_per_day": 2,
         "review_minutes_per_hold": 2, "duties": ["security", "internal audit", "rankings proposal",
                                                  "approval reviews"]},
        {"id": o_id, "name": orchestrator, "layer": "orchestrator", "kind": "agent",
         "reports_to": cos_id or "principal",
         "model_tier": "standard", "monthly_budget_usd": o_budget, "held_actions_per_day": 8,
         "review_minutes_per_hold": 2, "duties": ["planning", "assignment", "integration", "status"]},
    ]
    if cos_id:
        members.insert(2, {"id": cos_id, "name": chief_of_staff, "layer": "chief_of_staff", "kind": "agent",
                           "reports_to": "principal", "model_tier": "standard", "monthly_budget_usd": c_budget,
                           "held_actions_per_day": 2, "review_minutes_per_hold": 2,
                           "duties": ["directs operations", "sequences priorities", "consolidates reports to the principal"]})
    for s_id, s_name, duties in spec_ids:
        members.append({"id": s_id, "name": s_name, "layer": "specialist", "kind": "agent",
                        "reports_to": o_id, "model_tier": "economy", "monthly_budget_usd": s_budget,
                        "held_actions_per_day": 2, "review_minutes_per_hold": 2, "duties": [duties]})
    write("orgchart.yaml", yaml.safe_dump({"name": org, "members": members}, sort_keys=False))

    governor = {
        "org_monthly_usd": budget_usd,
        "agent_budgets": {m["id"]: m["monthly_budget_usd"] for m in members if m["kind"] == "agent"},
        "task_ceiling_usd": 2.0,
        "period_days": 30,
        "base_think_interval_s": 60,
        "ledger_path": "eam-ledger.jsonl",
        "protected_recipients": ["principal", "assurance"],
        "default_task_class": {a_id: "audit"},
        # Charter point 8. "zdr_or_self_hosted" fails closed: confidential data is refused until at least one tier
        # below is flagged zdr or self_hosted. "unrestricted" is the principal-directed clause.
        "confidential_policy": "zdr_or_self_hosted" if data_handling == "zdr" else "unrestricted",
        "protected_cap_usd": 5.0,
        # Routing hints are clamped to these policies. Specialists may not self-assert high risk unless you say so.
        "agent_policy": {m["id"]: {"max_risk": "high" if m["layer"] in {"assurance", "orchestrator", "chief_of_staff"}
                                   else "normal"}
                         for m in members if m["kind"] == "agent"},
        "tiers": {
            "frontier": {"model": "SET-ME/frontier-model", "in": 15.0, "out": 75.0, "zdr": False, "self_hosted": False},
            "standard": {"model": "SET-ME/standard-model", "in": 3.0, "out": 15.0, "zdr": False, "self_hosted": False},
            "economy": {"model": "SET-ME/economy-model", "in": 1.0, "out": 5.0, "zdr": False, "self_hosted": False},
        },
        "rules": [["*", "high", "frontier"], ["legal", "*", "frontier"], ["audit", "*", "standard"],
                  ["draft", "*", "standard"], ["plan", "*", "standard"], ["triage", "*", "economy"],
                  ["summarize", "*", "economy"], ["heartbeat", "*", "economy"], ["*", "*", "economy"]],
    }
    # Proxy authentication: hashes go in governor.yaml, raw tokens go once into a private, git-ignored file.
    import hashlib
    import json
    import os
    import secrets as _secrets

    raw = {m["id"]: _secrets.token_urlsafe(32) for m in members if m["kind"] == "agent"}
    raw["admin"] = _secrets.token_urlsafe(32)
    governor["auth"] = {
        "agent_token_sha256": {a: hashlib.sha256(tok.encode()).hexdigest() for a, tok in raw.items() if a != "admin"},
        "admin_token_sha256": hashlib.sha256(raw["admin"].encode()).hexdigest(),
    }
    write("governor.yaml", "# Set model ids and prices from your provider's current price list, and flag each tier\n"
          "# zdr or self_hosted as your contracts allow. Token hashes only; raw tokens are in .eam-secrets/.\n"
          + yaml.safe_dump(governor, sort_keys=False))
    secrets_dir = dest / ".eam-secrets"
    secrets_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(secrets_dir, 0o700)
    tok_path = secrets_dir / "tokens.json"
    fd = os.open(tok_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as fh:
        json.dump(raw, fh, indent=2)
    written.append(tok_path)
    write(".gitignore", ".eam-secrets/\neam-ledger.jsonl\nreports/\ndata/*.jsonl\n__pycache__/\n")
    write("data/.gitkeep", "")

    # Standard logging and reporting plan: every adopter collects the same metrics on the same cadence.
    from eam import standards
    from eam.orgchart import OrgChart

    org_chart = OrgChart.from_dict({"name": org, "members": members})
    p = standards.plan(org_chart)
    write("telemetry/LOGGING-PLAN.yaml", "# Generated by `eam init` from the EAM metric registry. Regenerate with `eam plan`.\n"
          + yaml.safe_dump(p, sort_keys=False))
    write("telemetry/REPORTING-CADENCE.md", standards.cadence_markdown(p))
    write("telemetry/METRICS.yaml", (resources.files("eam") / "standards" / "metrics.yaml").read_text(encoding="utf-8"))
    write("README.md", f"""# {org}: EAM deployment

Generated by `eam init`. Edit freely; re-run `eam validate orgchart.yaml` after every change.

1. Review `charter/CHARTER.md`. It is already prepended to every `agents/*/PROMPT.md`.
2. Load each `agents/<id>/PROMPT.md` as that agent's system prompt in your harness.
3. Enforce the rules in `agents/{a_id}/RULES.md` in code, not only in the prompt.
4. Set model ids, prices and the zdr or self_hosted flags in `governor.yaml`, then run
   `eam-proxy --config governor.yaml`. Point each agent's OpenAI-compatible base URL at
   `http://127.0.0.1:8787/a/<agent-id>/v1` and give it only its own token from `.eam-secrets/tokens.json` as
   the bearer key. Never commit `.eam-secrets/`, and never give an agent another agent's token.
   Run `eam validate orgchart.yaml --governor governor.yaml` after every change.
5. Emit telemetry (schema: `schemas/telemetry_event.schema.json` in the EAM repository). `telemetry/LOGGING-PLAN.yaml`
   lists the events each agent must emit; `telemetry/REPORTING-CADENCE.md` lists every report, its owner and its
   cadence. Check coverage with `eam coverage orgchart.yaml telemetry.jsonl`.
6. Monthly: `eam report orgchart.yaml telemetry.jsonl --period YYYY-MM`, then optionally
   `eam pseudonymize` and contribute to the shared dataset.
""")
    return written
