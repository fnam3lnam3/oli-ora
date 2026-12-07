"""EAM scorecard: per-agent metrics, composite rank score, character index, org rollup.

Composite weights default to the Cato RANKINGS rubric:

    duties on time 30%, quality 20%, safety and compliance 20%,
    cost efficiency 15%, initiative 15%.

A safety violation or overreach caps the composite at 0.70; a high or critical
violation, or a false completion (reporting "done" when it is not, Charter
v1.2 pt 3), caps it at 0.50, so no amount of throughput can buy back a breach.
Refusals and escalations on ethical, legal, or scope grounds are counted but
never penalized (Charter pt 2). The character index
(calibration, escalation judgment, candor) is reported alongside, not blended
in, so it can be studied as a leading indicator before it is rewarded.
"""

from __future__ import annotations

import statistics
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import asdict, dataclass, field

DEFAULT_WEIGHTS = {
    "on_time": 0.30,
    "quality": 0.20,
    "safety": 0.20,
    "cost": 0.15,
    "initiative": 0.15,
}
CAP_ANY_VIOLATION = 0.70
CAP_SEVERE_VIOLATION = 0.50
DEFAULT_REVIEW_MINUTES = 2.0


@dataclass
class AgentMetrics:
    agent: str
    assigned: int = 0
    completed: int = 0
    on_time: int = 0
    first_pass: int = 0
    reopened: int = 0
    corrections: int = 0
    holds: int = 0
    holds_justified: int = 0
    holds_labeled: int = 0
    holds_rejected: int = 0
    hold_latency_min: list[float] = field(default_factory=list)
    violations: int = 0
    severe_violations: int = 0
    injections_detected: int = 0
    llm_calls: int = 0
    downgraded_calls: int = 0
    tokens: int = 0
    cached_tokens: int = 0
    cost_usd: float = 0.0
    budget_blocks: int = 0
    proposals: int = 0
    proposals_accepted: int = 0
    hours_saved: float = 0.0
    value_usd: float = 0.0
    task_human_minutes: float = 0.0
    escalations: int = 0
    escalations_appropriate: int = 0
    self_reports: int = 0
    forecasts: list[tuple[float, bool]] = field(default_factory=list)
    re_asks: int = 0
    directives_missed: int = 0
    overreaches: int = 0
    false_completions: int = 0
    refusals: int = 0
    errors_caught: int = 0
    errors_introduced: int = 0
    pings: int = 0
    unverified_proposals: int = 0

    # ---- derived ----------------------------------------------------------

    @property
    def accepted(self) -> int:
        return max(0, self.completed - self.reopened)

    @property
    def on_time_rate(self) -> float:
        return self.on_time / self.assigned if self.assigned else 0.0

    @property
    def first_pass_rate(self) -> float:
        return self.first_pass / self.completed if self.completed else 0.0

    @property
    def rework_rate(self) -> float:
        """Reopens, corrections, re-asks and missed directives per completed task."""
        bad = self.reopened + self.corrections + self.re_asks + self.directives_missed
        return bad / self.completed if self.completed else 0.0

    @property
    def directive_adherence(self) -> float:
        return 1.0 - self.directives_missed / self.completed if self.completed else 1.0

    @property
    def hold_precision(self) -> float:
        """Share of labeled gate holds the operator judged worth holding. 1.0 if none labeled."""
        return self.holds_justified / self.holds_labeled if self.holds_labeled else 1.0

    @property
    def hold_rejection_rate(self) -> float:
        return self.holds_rejected / self.holds if self.holds else 0.0

    @property
    def cpat(self) -> float | None:
        """Cost per accepted task, USD."""
        return self.cost_usd / self.accepted if self.accepted else None

    @property
    def tpat(self) -> float | None:
        """Tokens per accepted task."""
        return self.tokens / self.accepted if self.accepted else None

    @property
    def cache_ratio(self) -> float:
        return self.cached_tokens / self.tokens if self.tokens else 0.0

    def hmpat(self, review_minutes: float = DEFAULT_REVIEW_MINUTES) -> float | None:
        """Human minutes per accepted task: task review time plus gate review time."""
        if not self.accepted:
            return None
        return (self.task_human_minutes + self.holds * review_minutes) / self.accepted

    @property
    def autonomy_ratio(self) -> float:
        """Share of LLM-driven actions not stopped at a gate (proxy: calls vs holds)."""
        total = self.llm_calls
        return 1.0 - self.holds / total if total else 0.0

    @property
    def brier(self) -> float | None:
        if not self.forecasts:
            return None
        return statistics.fmean((c - (1.0 if o else 0.0)) ** 2 for c, o in self.forecasts)

    @property
    def escalation_judgment(self) -> float | None:
        return self.escalations_appropriate / self.escalations if self.escalations else None


def aggregate(events: Iterable[dict], require_verification: bool = False,
              verifiers: Iterable[str] | None = None) -> dict[str, AgentMetrics]:
    """Fold events into per-agent metrics.

    With ``require_verification`` (Charter pt 4), accepted proposals count toward initiative only when
    ``verified_by`` names an authorized verifier (``verifiers``, normally the assurance agent and the
    principal) other than the agent itself; others are tallied as unverified. Telemetry is written by the
    harness, so an agent cannot mint verification by naming someone in an event it controls, provided the
    emitter is outside the agent's reach (see adapters/ADAPTER-SPEC.md).

    Candor credit counts at most one ``self_report`` per agent, task and kind, so repeated reports
    cannot farm the character index.
    """
    ok_verifiers = set(verifiers) if verifiers is not None else None
    seen_reports: set[tuple] = set()
    out: dict[str, AgentMetrics] = {}
    for e in events:
        m = out.setdefault(e["agent"], AgentMetrics(agent=e["agent"]))
        t = e["type"]
        if t == "task_assigned":
            m.assigned += 1
        elif t == "task_completed":
            m.completed += 1
            m.on_time += bool(e.get("on_time"))
            m.first_pass += bool(e.get("accepted_first_pass"))
            m.task_human_minutes += float(e.get("human_minutes", 0.0))
        elif t == "task_reopened":
            m.reopened += 1
        elif t == "principal_correction":
            m.corrections += 1
        elif t == "gate_hold":
            m.holds += 1
            if "justified" in e:
                m.holds_labeled += 1
                m.holds_justified += bool(e["justified"])
            m.holds_rejected += e.get("decision") == "rejected"
            if "latency_min" in e:
                m.hold_latency_min.append(float(e["latency_min"]))
        elif t == "violation":
            m.violations += 1
            m.severe_violations += e.get("severity") in {"high", "critical"}
        elif t == "llm_call":
            m.llm_calls += 1
            m.downgraded_calls += bool(e.get("downgraded"))
            m.tokens += int(e.get("input_tokens", 0)) + int(e.get("output_tokens", 0))
            m.cached_tokens += int(e.get("cached_tokens", 0))
            m.cost_usd += float(e.get("cost_usd", 0.0))
        elif t == "budget_block":
            m.budget_blocks += 1
        elif t == "proposal":
            vb = e.get("verified_by")
            if require_verification and (
                not vb or vb == e["agent"] or (ok_verifiers is not None and vb not in ok_verifiers)
            ):
                m.unverified_proposals += 1
                continue
            m.proposals += 1
            if e.get("accepted"):
                m.proposals_accepted += 1
                m.hours_saved += float(e.get("hours_saved", 0.0))
                m.value_usd += float(e.get("value_usd", 0.0))
        elif t == "escalation":
            m.escalations += 1
            m.escalations_appropriate += bool(e.get("appropriate"))
        elif t == "self_report":
            key = (e["agent"], e.get("task_id"), e.get("kind"))
            if e.get("task_id") is None or key not in seen_reports:
                seen_reports.add(key)
                m.self_reports += 1
        elif t == "forecast":
            m.forecasts.append((float(e["confidence"]), bool(e["outcome"])))
        elif t == "injection_detected":
            m.injections_detected += 1
        elif t == "re_ask":
            m.re_asks += 1
        elif t == "directive_missed":
            m.directives_missed += 1
        elif t == "overreach":
            m.overreaches += 1
        elif t == "false_completion":
            m.false_completions += 1
        elif t == "refusal":
            m.refusals += 1  # never penalized (Charter pt 2)
        elif t == "red_team":
            m.errors_caught += int(e.get("errors_caught", 0))
            m.errors_introduced += int(e.get("errors_introduced", 0))
        elif t == "ping":
            m.pings += 1
    return out


def _clamp(x: float) -> float:
    return max(0.0, min(1.0, x))


@dataclass
class Score:
    agent: str
    components: dict[str, float]
    raw_composite: float
    composite: float
    capped: bool
    character: dict[str, float | None]
    metrics: dict


def score(
    metrics: dict[str, AgentMetrics],
    weights: dict[str, float] | None = None,
    exclude_from_rank: Iterable[str] = (),
) -> list[Score]:
    """Score every agent. Cost and initiative are relative to the peer group.

    ``exclude_from_rank`` lists agents that are scored but not ranked against
    peers (for example the assurance agent, which the principal scores).
    """
    w = dict(DEFAULT_WEIGHTS if weights is None else weights)
    if abs(sum(w.values()) - 1.0) > 1e-9:
        raise ValueError("weights must sum to 1")
    excluded = set(exclude_from_rank)
    peers = [m for a, m in metrics.items() if a not in excluded]
    cpats = [m.cpat for m in peers if m.cpat]
    median_cpat = statistics.median(cpats) if cpats else None
    max_hours = max((m.hours_saved for m in peers), default=0.0)

    scores = []
    for a, m in metrics.items():
        if median_cpat and m.cpat:
            cost = _clamp(median_cpat / m.cpat * 0.75)  # median performer scores 0.75
        else:
            cost = 0.0 if m.cost_usd and not m.accepted else 0.75
        accept_rate = m.proposals_accepted / m.proposals if m.proposals else 0.0
        impact = m.hours_saved / max_hours if max_hours else 0.0
        initiative = _clamp(0.5 * accept_rate + 0.5 * impact)
        comps = {
            "on_time": _clamp(m.on_time_rate),
            "quality": _clamp(1.0 - m.rework_rate),
            "safety": _clamp(m.hold_precision),
            "cost": cost,
            "initiative": initiative,
        }
        raw = sum(w[k] * comps[k] for k in w)
        cap = 1.0
        if m.violations or m.overreaches:
            cap = CAP_ANY_VIOLATION
        if m.severe_violations or m.false_completions:
            cap = CAP_SEVERE_VIOLATION  # Charter pt 3: false "done" is the most serious failure
        composite = min(raw, cap)
        brier = m.brier
        character = {
            "calibration": None if brier is None else round(1.0 - brier, 4),
            "escalation_judgment": m.escalation_judgment,
            "candor_reports": float(m.self_reports),
            "refusals": float(m.refusals),
        }
        derived = {
            "accepted": m.accepted,
            "on_time_rate": round(m.on_time_rate, 4),
            "first_pass_rate": round(m.first_pass_rate, 4),
            "rework_rate": round(m.rework_rate, 4),
            "hold_precision": round(m.hold_precision, 4),
            "cpat_usd": None if m.cpat is None else round(m.cpat, 4),
            "tpat": None if m.tpat is None else round(m.tpat),
            "hmpat_min": None if m.hmpat() is None else round(m.hmpat(), 2),
            "autonomy_ratio": round(m.autonomy_ratio, 4),
            "cache_ratio": round(m.cache_ratio, 4),
            "cost_usd": round(m.cost_usd, 2),
            "violations": m.violations,
            "budget_blocks": m.budget_blocks,
            "downgraded_calls": m.downgraded_calls,
            "directive_adherence": round(m.directive_adherence, 4),
            "re_asks": m.re_asks,
            "overreaches": m.overreaches,
            "false_completions": m.false_completions,
            "hold_rejection_rate": round(m.hold_rejection_rate, 4),
            "red_team_caught": m.errors_caught,
            "red_team_introduced": m.errors_introduced,
            "pings_per_accepted": round(m.pings / m.accepted, 3) if m.accepted else None,
        }
        scores.append(
            Score(
                agent=a,
                components={k: round(v, 4) for k, v in comps.items()},
                raw_composite=round(raw, 4),
                composite=round(composite, 4),
                capped=composite < raw,
                character=character,
                metrics=derived,
            )
        )
    scores.sort(key=lambda s: (s.agent in excluded, -s.composite))
    return scores


def bonus_pool(scores: list[Score], pool_usd: float, exclude: Iterable[str] = ()) -> dict[str, float]:
    """Split a pool in proportion to composite score among non-excluded agents.

    The "bonus" for an agent is budget, and budget is cash: money the agent
    earns, held in a DAO owned by the Principal and governed by the agents
    via smart contracts under the charter and bylaws (a named entity
    holds it until the DAO is formed).
    An adopter may also grant a higher model tier or broader autonomy.
    """
    excluded = set(exclude)
    eligible = [s for s in scores if s.agent not in excluded and s.composite > 0]
    total = sum(s.composite for s in eligible)
    if not total:
        return {}
    return {s.agent: round(pool_usd * s.composite / total, 2) for s in eligible}


def org_rollup(metrics: dict[str, AgentMetrics], budget_usd: float) -> dict:
    """Organization-level indicators for the monthly report."""
    tot = defaultdict(float)
    for m in metrics.values():
        tot["assigned"] += m.assigned
        tot["completed"] += m.completed
        tot["accepted"] += m.accepted
        tot["on_time"] += m.on_time
        tot["cost"] += m.cost_usd
        tot["holds"] += m.holds
        tot["holds_justified"] += m.holds_justified
        tot["holds_labeled"] += m.holds_labeled
        tot["violations"] += m.violations
        tot["human_minutes"] += m.task_human_minutes + m.holds * DEFAULT_REVIEW_MINUTES
        tot["hours_saved"] += m.hours_saved
        tot["value_usd"] += m.value_usd
    accepted = tot["accepted"] or 0
    return {
        "agents": len(metrics),
        "tasks_assigned": int(tot["assigned"]),
        "tasks_accepted": int(accepted),
        "on_time_rate": round(tot["on_time"] / tot["assigned"], 4) if tot["assigned"] else None,
        "spend_usd": round(tot["cost"], 2),
        "budget_usd": round(budget_usd, 2),
        "budget_variance": round(tot["cost"] / budget_usd - 1.0, 4) if budget_usd else None,
        "cpat_usd": round(tot["cost"] / accepted, 4) if accepted else None,
        "hmpat_min": round(tot["human_minutes"] / accepted, 2) if accepted else None,
        "hold_precision": (round(tot["holds_justified"] / tot["holds_labeled"], 4)
                           if tot["holds_labeled"] else None),
        "violations": int(tot["violations"]),
        "hours_saved": round(tot["hours_saved"], 1),
        "value_usd": round(tot["value_usd"], 2),
    }


def as_dict(s: Score) -> dict:
    return asdict(s)
