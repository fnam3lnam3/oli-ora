"""EAM org chart: roles, reporting lines, separation of duties, staffing math.

An EAM org chart is a directed reporting graph of human and agent members.
Six layers are recognized:

    L0  principal        Accountable human. Licensed where the work requires it.
    L1  assurance        Independent audit/CISO agent. Reports only to L0.
    L2a chief_of_staff   Optional. Sits between the principal and the orchestrator.
                         Directs operations; never directs or supervises assurance.
    L2  orchestrator     PMO agent.
    L3  specialist     Persistent functional agents.
    L4  ephemeral      Task-scoped swarm workers under a budget lease.

Humans may also hold the "operator" role: approvers at safety gates.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path

LAYERS = ("principal", "assurance", "chief_of_staff", "orchestrator", "specialist", "ephemeral", "operator")
AGENT_LAYERS = {"assurance", "chief_of_staff", "orchestrator", "specialist", "ephemeral"}
HUMAN_LAYERS = {"principal", "operator"}

# Build-up stages. Each stage lists the structural minimum to operate at it.
STAGES = {
    0: "Copilot: one human, assistive AI, no persistent agent",
    1: "Single persistent agent under a principal",
    2: "Orchestrator plus specialists plus independent assurance",
    3: "Agent department: five or more specialists, dedicated human operator(s)",
    4: "Swarm: ephemeral workers spawned under budget leases",
}


@dataclass
class Member:
    id: str
    name: str
    layer: str
    kind: str  # "human" | "agent"
    reports_to: str | None = None
    entities: list[str] = field(default_factory=list)
    model_tier: str | None = None
    monthly_budget_usd: float | None = None
    # Expected held actions per day that need a human decision (agents only).
    held_actions_per_day: float = 0.0
    # Minutes of human review per held action (agents only).
    review_minutes_per_hold: float = 2.0
    # Human oversight minutes available per day (humans only).
    oversight_minutes_per_day: float = 0.0
    duties: list[str] = field(default_factory=list)
    # Role title (portable) versus name (the team's own choice of first name).
    role: str | None = None
    namesake: str | None = None
    # Segmentation family: the data, channel and credential boundary this member lives in.
    family: str | None = None
    # live | launched | planned | on_hold
    status: str | None = None


@dataclass
class OrgChart:
    name: str
    members: dict[str, Member]

    # ---- loading -----------------------------------------------------------

    @classmethod
    def load(cls, path: str | Path) -> "OrgChart":
        path = Path(path)
        text = path.read_text()
        if path.suffix in {".yaml", ".yml"}:
            import yaml

            data = yaml.safe_load(text)
        else:
            data = json.loads(text)
        return cls.from_dict(data)

    @classmethod
    def from_dict(cls, data: dict) -> "OrgChart":
        members = {}
        for raw in data["members"]:
            m = Member(**raw)
            if m.id in members:
                raise ValueError(f"duplicate member id: {m.id}")
            members[m.id] = m
        return cls(name=data.get("name", "unnamed"), members=members)

    # ---- structure ---------------------------------------------------------

    def by_layer(self, layer: str) -> list[Member]:
        return [m for m in self.members.values() if m.layer == layer]

    def agents(self) -> list[Member]:
        return [m for m in self.members.values() if m.kind == "agent"]

    def humans(self) -> list[Member]:
        return [m for m in self.members.values() if m.kind == "human"]

    def chain(self, member_id: str) -> list[str]:
        """Reporting chain from member up to the root. Raises on cycles."""
        seen: list[str] = []
        cur = self.members[member_id]
        while cur.reports_to is not None:
            if cur.id in seen:
                raise ValueError(f"reporting cycle at {cur.id}")
            seen.append(cur.id)
            cur = self.members[cur.reports_to]
        seen.append(cur.id)
        return seen

    def validate(self) -> list[str]:
        """Return a list of EAM structural violations (empty means compliant)."""
        errors: list[str] = []
        principals = self.by_layer("principal")
        if len(principals) != 1:
            errors.append(f"exactly one principal required, found {len(principals)}")
        for m in self.members.values():
            if m.layer not in LAYERS:
                errors.append(f"{m.id}: unknown layer {m.layer!r}")
                continue
            if m.kind not in {"human", "agent"}:
                errors.append(f"{m.id}: kind must be human or agent")
            if m.layer in HUMAN_LAYERS and m.kind != "human":
                errors.append(f"{m.id}: layer {m.layer} must be held by a human")
            if m.layer in AGENT_LAYERS and m.kind != "agent":
                errors.append(f"{m.id}: layer {m.layer} is an agent layer")
            if m.reports_to is not None and m.reports_to not in self.members:
                errors.append(f"{m.id}: reports_to {m.reports_to!r} not found")
                continue
            if m.layer == "principal" and m.reports_to is not None:
                errors.append(f"{m.id}: principal must be the root")
            if m.layer != "principal" and m.reports_to is None:
                errors.append(f"{m.id}: every non-principal member needs a reporting line")
            # Independence: assurance reports to the principal directly.
            if m.layer == "assurance" and m.reports_to is not None:
                boss = self.members[m.reports_to]
                if boss.layer != "principal":
                    errors.append(f"{m.id}: assurance must report directly to the principal")
            if m.kind == "human" and m.reports_to is not None and self.members[m.reports_to].kind == "agent":
                errors.append(f"{m.id}: a human may not report to an agent")
            if m.layer == "chief_of_staff":
                if m.reports_to is not None and self.members[m.reports_to].layer != "principal":
                    errors.append(f"{m.id}: chief_of_staff must report directly to the principal")
            if m.layer == "orchestrator" and m.reports_to is not None:
                if self.members[m.reports_to].layer not in {"principal", "chief_of_staff"}:
                    errors.append(f"{m.id}: orchestrator must report to the principal or the chief_of_staff")
            # No agent may supervise its auditor.
            if m.layer == "assurance":
                for other in self.members.values():
                    if other.reports_to == m.id and other.kind == "agent":
                        errors.append(
                            f"{m.id}: assurance must not manage agents ({other.id} reports to it)"
                        )
            if m.kind == "agent" and m.layer != "ephemeral" and m.monthly_budget_usd is None:
                errors.append(f"{m.id}: persistent agents need monthly_budget_usd")
        if len(self.by_layer("chief_of_staff")) > 1:
            errors.append("at most one chief_of_staff is allowed")
        if not errors:
            for m in self.members.values():
                try:
                    self.chain(m.id)
                except ValueError as exc:
                    errors.append(str(exc))
                    break
        # Separation-of-duties trigger: two or more persistent agents require assurance.
        persistent = [a for a in self.agents() if a.layer in {"orchestrator", "specialist"}]
        if len(persistent) >= 2 and not self.by_layer("assurance"):
            errors.append("two or more persistent agents require an independent assurance agent")
        return errors

    # ---- staffing math -----------------------------------------------------

    def oversight_demand_minutes(self) -> float:
        """Daily human minutes needed to clear gate holds across all agents."""
        return sum(a.held_actions_per_day * a.review_minutes_per_hold for a in self.agents())

    def oversight_capacity_minutes(self) -> float:
        return sum(h.oversight_minutes_per_day for h in self.humans())

    def oversight_utilization(self) -> float:
        cap = self.oversight_capacity_minutes()
        return math.inf if cap == 0 else self.oversight_demand_minutes() / cap

    def operators_needed(self, operator_minutes: float = 120.0, target_util: float = 0.7) -> int:
        """Additional human operators required to keep utilization at or under target.

        Utilization above roughly 0.7 is the queueing knee (M/M/1 waiting time
        grows as rho / (1 - rho)); beyond it approval latency, and the temptation
        to rubber-stamp, rise sharply.
        """
        demand = self.oversight_demand_minutes()
        cap = self.oversight_capacity_minutes()
        shortfall = demand / target_util - cap
        return max(0, math.ceil(shortfall / operator_minutes))

    def stage(self) -> int:
        agents = self.agents()
        if not agents:
            return 0
        if self.by_layer("ephemeral"):
            return 4
        specialists = self.by_layer("specialist")
        if len(specialists) >= 5 and self.by_layer("operator"):
            return 3
        if self.by_layer("orchestrator") and self.by_layer("assurance"):
            return 2
        return 1

    def monthly_budget_usd(self) -> float:
        return sum(a.monthly_budget_usd or 0.0 for a in self.agents())

    def summary(self) -> dict:
        return {
            "name": self.name,
            "stage": self.stage(),
            "stage_label": STAGES[self.stage()],
            "humans": len(self.humans()),
            "agents": len(self.agents()),
            "agent_to_human_ratio": round(len(self.agents()) / max(1, len(self.humans())), 2),
            "monthly_budget_usd": round(self.monthly_budget_usd(), 2),
            "oversight_demand_min_per_day": round(self.oversight_demand_minutes(), 1),
            "oversight_capacity_min_per_day": round(self.oversight_capacity_minutes(), 1),
            "oversight_utilization": round(self.oversight_utilization(), 3),
            "additional_operators_needed": self.operators_needed(),
            "violations": self.validate(),
        }


def check_governor_alignment(org: OrgChart, gov_cfg: dict) -> list[str]:
    """Cross-check an org chart against a governor config so no live agent runs unmetered or unrouted."""
    errs: list[str] = []
    leases = gov_cfg.get("agent_budgets", {})
    live = [a for a in org.agents() if a.status not in {"planned", "on_hold"}]
    for a in live:
        if a.id not in leases:
            errs.append(f"{a.id}: live agent has no budget lease in the governor (it would be refused as unknown)")
    for name in leases:
        if name not in org.members:
            errs.append(f"{name}: governor lease for an agent that is not in the org chart")
    tokens = (gov_cfg.get("auth") or {}).get("agent_token_sha256", {})
    if gov_cfg.get("auth"):
        for a in live:
            if a.id not in tokens:
                errs.append(f"{a.id}: live agent has no proxy token hash")
    if sum(leases.values()) > gov_cfg.get("org_monthly_usd", 0) + 1e-9:
        errs.append("agent leases exceed the organization cap")
    return errs
