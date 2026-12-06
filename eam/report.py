"""Monthly EAM report: structure check, org rollup, ranked scorecard, character index."""

from __future__ import annotations

import json
from pathlib import Path

from eam.orgchart import OrgChart
from eam.scorecard import aggregate, as_dict, bonus_pool, org_rollup, score
from eam.telemetry import read_jsonl


def _fmt(v, pct=False, money=False):
    if v is None:
        return "n/a"
    if pct:
        return f"{v * 100:.1f}%"
    if money:
        return f"${v:,.2f}"
    return f"{v}"


def build(org_path: str | Path, telemetry_path: str | Path, period: str,
          bonus_pool_usd: float = 0.0, skip_invalid: bool = False) -> dict:
    org = OrgChart.load(org_path)
    stats: dict = {}
    events = list(read_jsonl(telemetry_path, skip_invalid=skip_invalid, stats=stats))
    assurance = [m.id for m in org.by_layer("assurance")]
    # Charter pt 4: recognition is verified by assurance or the principal, never self-reported.
    verifiers = assurance + [m.id for m in org.by_layer("principal")]
    metrics = aggregate(events, require_verification=True, verifiers=verifiers)
    scores = score(metrics, exclude_from_rank=assurance)
    return {
        "period": period,
        "org": org.summary(),
        "rollup": org_rollup(metrics, org.monthly_budget_usd()),
        "scores": [as_dict(s) for s in scores],
        "recused": assurance,
        "bonus_pool": bonus_pool(scores, bonus_pool_usd, exclude=assurance) if bonus_pool_usd else {},
        "events": len(events),
        "invalid_events_skipped": stats.get("invalid", 0),
    }


def to_markdown(r: dict) -> str:
    o, ru = r["org"], r["rollup"]
    lines = [
        f"# EAM Monthly Report: {o['name']}, {r['period']}",
        "",
        "## Summary",
        f"- Stage {o['stage']}: {o['stage_label']}.",
        f"- Agents {o['agents']}, humans {o['humans']} (agent-to-human ratio {o['agent_to_human_ratio']}).",
        f"- Spend {_fmt(ru['spend_usd'], money=True)} against budget "
        f"{_fmt(ru['budget_usd'], money=True)} (variance {_fmt(ru['budget_variance'], pct=True)}).",
        f"- Tasks accepted {ru['tasks_accepted']} of {ru['tasks_assigned']} assigned; on-time "
        f"{_fmt(ru['on_time_rate'], pct=True)}.",
        f"- Cost per accepted task {_fmt(ru['cpat_usd'], money=True)}; human minutes per accepted "
        f"task {_fmt(ru['hmpat_min'])}.",
        f"- Gate-hold precision {_fmt(ru['hold_precision'], pct=True)}; violations {ru['violations']}.",
        f"- Oversight utilization {_fmt(o['oversight_utilization'], pct=True)}; additional operators "
        f"needed: {o['additional_operators_needed']}.",
        "",
        "## Structure check",
    ]
    lines += [f"- VIOLATION: {v}" for v in o["violations"]] or ["- Compliant with EAM structural rules."]
    lines += [
        "",
        "## Rankings (proposed by assurance; principal decides)",
        "",
        "| Rank | Agent | Composite | On time | Quality | Safety | Cost | Initiative | Capped | CPAT | HMPAT |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    rank = 0
    for s in r["scores"]:
        recused = s["agent"] in r["recused"]
        rank_s = "recused" if recused else str(rank := rank + 1)
        c, m = s["components"], s["metrics"]
        lines.append(
            f"| {rank_s} | {s['agent']} | {s['composite']:.3f} | {c['on_time']:.2f} | "
            f"{c['quality']:.2f} | {c['safety']:.2f} | {c['cost']:.2f} | {c['initiative']:.2f} | "
            f"{'yes' if s['capped'] else 'no'} | {_fmt(m['cpat_usd'], money=True)} | "
            f"{_fmt(m['hmpat_min'])} |"
        )
    lines += [
        "",
        "## Character index (reported, not yet weighted)",
        "",
        "| Agent | Calibration (1 - Brier) | Escalation judgment | Candor reports |",
        "|---|---|---|---|",
    ]
    for s in r["scores"]:
        ch = s["character"]
        lines.append(
            f"| {s['agent']} | {_fmt(ch['calibration'])} | "
            f"{_fmt(ch['escalation_judgment'], pct=True)} | {int(ch['candor_reports'])} |"
        )
    if r["bonus_pool"]:
        lines += ["", "## Proposed budget-bonus allocation", ""]
        lines += [f"- {a}: {_fmt(v, money=True)}" for a, v in r["bonus_pool"].items()]
    lines += ["", f"_Events processed: {r['events']}._", ""]
    return "\n".join(lines)


def write(r: dict, out_dir: str | Path) -> tuple[Path, Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    md, js = out / f"eam-report-{r['period']}.md", out / f"eam-report-{r['period']}.json"
    md.write_text(to_markdown(r))
    js.write_text(json.dumps(r, indent=2))
    return md, js
