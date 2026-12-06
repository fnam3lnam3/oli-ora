"""Hierarchical token-budget governor and rule-based model router.

Three budget scopes nest: organization (monthly) > agent (monthly lease) >
task (per-request ceiling). Before each LLM call the governor:

  1. Classifies the request (task class and risk) and picks the preferred tier
     from the routing rules.
  2. Computes pace: actual spend against a linear burn line for the period.
     Ahead of pace, it downgrades one tier per pace band; the highest-risk work
     keeps its tier until the hard ceiling.
  3. Enforces ceilings. At 100 percent of an agent's lease (or the org cap),
     calls are refused except on the protected channel: messages to the
     principal and to the assurance agent, on the cheapest tier, so a
     budget-exhausted agent can still say so.
  4. Recommends a minimum think interval for persistent loops (Headlong-style
     background cognition) that lengthens as budget tightens.

The governor holds no secrets and makes no network calls; the proxy module
puts it in front of an OpenAI-compatible endpoint.
"""

from __future__ import annotations

import json
import math
import os
import threading
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Tiers from most to least capable. Prices are per million tokens (input, output)
# and are configuration, not constants: set them from the provider's price list.
DEFAULT_TIERS: dict[str, dict] = {
    "frontier": {"model": "anthropic/claude-opus", "in": 15.0, "out": 75.0},
    "standard": {"model": "anthropic/claude-sonnet", "in": 3.0, "out": 15.0},
    "economy": {"model": "anthropic/claude-haiku", "in": 1.0, "out": 5.0},
    "local": {"model": "local/open-weights", "in": 0.0, "out": 0.0},
}
TIER_ORDER = ["frontier", "standard", "economy", "local"]

# (task_class, risk) -> preferred tier. First match wins; "*" is a wildcard.
DEFAULT_RULES: list[tuple[str, str, str]] = [
    ("*", "high", "frontier"),  # legal judgment, money, client-facing commitments
    ("legal", "*", "frontier"),
    ("audit", "*", "standard"),
    ("draft", "*", "standard"),
    ("plan", "*", "standard"),
    ("triage", "*", "economy"),
    ("summarize", "*", "economy"),
    ("heartbeat", "*", "local"),  # idle background thought
    ("*", "*", "economy"),
]

# Pace bands: spend / linear burn line. Each band crossed drops one tier.
PACE_BANDS = (1.10, 1.30, 1.60)
# Pace is not judged until this fraction of the period has elapsed, so one early call cannot look 1000x over pace.
MIN_ELAPSED_FRACTION = 0.02
DATA_CLASSES = ("public", "internal", "confidential")
RISKS = ("normal", "high")
CONFIDENTIAL_POLICIES = ("zdr_or_self_hosted", "unrestricted")


@dataclass
class Decision:
    allowed: bool
    tier: str | None
    model: str | None
    preferred_tier: str
    downgraded: bool
    reason: str
    max_output_tokens: int | None
    min_think_interval_s: int
    reservation_usd: float = 0.0  # held against the budget until record() or release()
    protected: bool = False
    data_class: str = "internal"


@dataclass
class Budget:
    monthly_usd: float
    spent_usd: float = 0.0
    reserved_usd: float = 0.0

    @property
    def remaining(self) -> float:
        return self.monthly_usd - self.spent_usd - self.reserved_usd


@dataclass
class Governor:
    org_monthly_usd: float
    agent_budgets: dict[str, float]
    task_ceiling_usd: float = 2.0
    tiers: dict[str, dict] = field(default_factory=lambda: dict(DEFAULT_TIERS))
    rules: list[tuple[str, str, str]] = field(default_factory=lambda: list(DEFAULT_RULES))
    protected_recipients: set[str] = field(default_factory=lambda: {"principal", "assurance"})
    period_start: datetime | None = None
    period_days: int = 30
    base_think_interval_s: int = 60
    ledger_path: Path | None = None
    # agent -> task class used when a client sends no X-EAM-Task-Class header
    default_task_class: dict[str, str] = field(default_factory=dict)
    # Spend ceiling per agent per period on the protected channel (messages to the principal or assurance
    # once a budget is exhausted). Without a cap, a header alone would unlock unlimited spend.
    protected_cap_usd: float = 5.0
    # Charter point 8 data-handling clause. "zdr_or_self_hosted": confidential data may only use tiers flagged
    # zdr or self_hosted (fail closed if none). "unrestricted": the principal-directed clause.
    confidential_policy: str = "zdr_or_self_hosted"
    # Per-agent authority over routing hints that a client could otherwise self-assert:
    #   max_risk: highest risk the agent may claim ("normal" or "high"); data_class: floor for the agent's data;
    #   task_classes: if set, the only task classes the agent may claim.
    agent_policy: dict[str, dict] = field(default_factory=dict)
    # Proxy authentication: {"agent_token_sha256": {agent: hex}, "admin_token_sha256": hex}. Hashes only; raw
    # tokens are issued once by `eam init` into a file that is never committed.
    auth: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        self._lock = threading.RLock()
        self.ledger_errors = 0
        self.protected_spent: dict[str, float] = {}
        if self.confidential_policy not in CONFIDENTIAL_POLICIES:
            raise ValueError(f"confidential_policy must be one of {CONFIDENTIAL_POLICIES}")
        for name, tier in self.tiers.items():
            for k in ("model", "in", "out"):
                if k not in tier:
                    raise ValueError(f"tier {name!r} is missing {k!r}")
        for c, r, tier in self.rules:
            if tier not in TIER_ORDER:
                raise ValueError(f"rule ({c}, {r}) routes to unknown tier {tier!r}")
        for a, pol in self.agent_policy.items():
            if a not in self.agent_budgets:
                raise ValueError(f"agent_policy for unknown agent {a!r}")
            if pol.get("max_risk", "high") not in RISKS or pol.get("data_class", "public") not in DATA_CLASSES:
                raise ValueError(f"bad agent_policy for {a!r}")
        self.org = Budget(self.org_monthly_usd)
        self.agents = {a: Budget(v) for a, v in self.agent_budgets.items()}
        if self.period_start is None:
            now = datetime.now(timezone.utc)
            self.period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if sum(self.agent_budgets.values()) > self.org_monthly_usd + 1e-9:
            raise ValueError("agent leases exceed the organization cap")
        if self.ledger_path and Path(self.ledger_path).exists():
            self._replay(Path(self.ledger_path))

    # ---- configuration ----------------------------------------------------

    @classmethod
    def from_file(cls, path: str | Path) -> "Governor":
        import yaml

        cfg = yaml.safe_load(Path(path).read_text())
        rules = [tuple(r) for r in cfg.pop("rules", DEFAULT_RULES)]
        if "period_start" in cfg and isinstance(cfg["period_start"], str):
            cfg["period_start"] = datetime.fromisoformat(cfg["period_start"])
        if "protected_recipients" in cfg:
            cfg["protected_recipients"] = set(cfg["protected_recipients"])
        if "ledger_path" in cfg:
            cfg["ledger_path"] = Path(cfg["ledger_path"])
        return cls(rules=rules, **cfg)

    # ---- pricing and routing ----------------------------------------------

    def price(self, tier: str, input_tokens: int, output_tokens: int) -> float:
        t = self.tiers[tier]
        return (input_tokens * t["in"] + output_tokens * t["out"]) / 1_000_000

    def preferred_tier(self, task_class: str, risk: str) -> str:
        for c, r, tier in self.rules:
            if c in ("*", task_class) and r in ("*", risk):
                return tier
        return "economy"

    def _elapsed_fraction(self, now: datetime) -> float:
        secs = (now - self.period_start).total_seconds()
        return min(1.0, max(MIN_ELAPSED_FRACTION, secs / (self.period_days * 86400)))

    def _maybe_roll(self, now: datetime) -> None:
        """Start a new budget period when the current one has ended (a long-running proxy must not stay exhausted)."""
        length = self.period_days * 86400
        elapsed = (now - self.period_start).total_seconds()
        if elapsed < length:
            return
        n = int(elapsed // length)
        self.period_start = self.period_start + timedelta(seconds=n * length)
        for b in (self.org, *self.agents.values()):
            b.spent_usd = 0.0
        self.protected_spent = {}

    def pace(self, agent: str, now: datetime | None = None) -> float:
        """Spend relative to linear burn. 1.0 = on pace; 1.3 = 30 percent ahead."""
        now = now or datetime.now(timezone.utc)
        b = self.agents[agent]
        expected = b.monthly_usd * self._elapsed_fraction(now)
        return b.spent_usd / expected if expected > 0 else 0.0

    def _step_down(self, tier: str, steps: int) -> str:
        i = min(len(TIER_ORDER) - 1, TIER_ORDER.index(tier) + steps)
        # Never route to "local" unless the tier list has a local model configured.
        while TIER_ORDER[i] not in self.tiers and i > 0:
            i -= 1
        return TIER_ORDER[i]

    def _cheapest(self) -> str:
        return min(self.tiers, key=lambda t: (self.tiers[t]["in"] + self.tiers[t]["out"], t))

    # ---- decision ---------------------------------------------------------

    def _allowed_tiers(self, data_class: str) -> list[str]:
        """Tiers a request of this data class may use under the organization's point 8 clause."""
        names = [n for n in TIER_ORDER if n in self.tiers]
        if data_class == "confidential" and self.confidential_policy == "zdr_or_self_hosted":
            return [n for n in names if self.tiers[n].get("zdr") or self.tiers[n].get("self_hosted")]
        return names

    def _clamp_claims(self, agent: str, task_class: str, risk: str, data_class: str | None) -> tuple[str, str, str, list[str]]:
        """Apply the agent's policy to hints the client supplied; hints may be lowered by policy, never trusted upward."""
        pol = self.agent_policy.get(agent, {})
        notes: list[str] = []
        if risk not in RISKS:
            risk = "normal"
        if risk == "high" and pol.get("max_risk", "high") == "normal":
            risk = "normal"
            notes.append("risk claim above policy ignored")
        classes = pol.get("task_classes")
        if classes and task_class not in classes:
            notes.append(f"task class {task_class!r} not permitted; using {classes[0]!r}")
            task_class = classes[0]
        floor = pol.get("data_class", "public")
        claimed = data_class if data_class in DATA_CLASSES else floor
        # A client may raise the data class but never lower it below the agent's floor.
        dc = max(floor, claimed, key=DATA_CLASSES.index)
        return task_class, risk, dc, notes

    def decide(
        self,
        agent: str,
        task_class: str = "general",
        risk: str = "normal",
        est_input_tokens: int = 2000,
        est_output_tokens: int = 800,
        recipient_role: str | None = None,
        now: datetime | None = None,
        data_class: str | None = None,
        reserve: bool = False,
    ) -> Decision:
        """Route one call. With ``reserve=True`` the estimated cost is held against the budget until
        ``record`` or ``release`` settles it, so concurrent callers cannot all pass the same check."""
        now = now or datetime.now(timezone.utc)
        with self._lock:
            return self._decide_locked(agent, task_class, risk, est_input_tokens, est_output_tokens,
                                       recipient_role, now, data_class, reserve)

    def _decide_locked(self, agent, task_class, risk, est_input_tokens, est_output_tokens,
                       recipient_role, now, data_class, reserve) -> Decision:
        if agent not in self.agents:
            return Decision(False, None, None, "none", False, "unknown agent", None, 0)
        self._maybe_roll(now)
        task_class, risk, dc, notes = self._clamp_claims(agent, task_class, risk, data_class)
        pref = self.preferred_tier(task_class, risk)
        allowed = self._allowed_tiers(dc)
        if not allowed:
            return Decision(False, None, None, pref, False,
                            f"no tier is permitted for {dc} data under policy {self.confidential_policy}",
                            None, 0, data_class=dc)
        b = self.agents[agent]
        p = self.pace(agent, now)
        tightness = max(b.spent_usd / b.monthly_usd if b.monthly_usd else 1.0, 0.0)
        interval = int(self.base_think_interval_s * (1 + 4 * tightness**2))

        protected = recipient_role in self.protected_recipients
        exhausted = b.remaining <= 0 or self.org.remaining <= 0
        if exhausted and not protected:
            return Decision(
                False, None, None, pref, False,
                "budget exhausted: only messages to principal or assurance allowed",
                None, interval * 10, data_class=dc,
            )
        if exhausted and protected:
            tier = min(allowed, key=lambda n: (self.tiers[n]["in"] + self.tiers[n]["out"], n))
            est = self.price(tier, est_input_tokens, 400)
            used = self.protected_spent.get(agent, 0.0)
            if used + est > self.protected_cap_usd:
                return Decision(False, None, None, pref, False,
                                "protected channel cap reached for this period", None, interval * 10, data_class=dc)
            if reserve:
                self.protected_spent[agent] = used + est
            return Decision(
                True, tier, self.tiers[tier]["model"], pref, tier != pref,
                "protected channel on exhausted budget", 400, interval * 10,
                reservation_usd=est if reserve else 0.0, protected=True, data_class=dc,
            )

        steps = sum(p > band for band in PACE_BANDS)
        if risk == "high":
            steps = 0  # high-risk work keeps its tier until the hard ceiling
        tier = self._step_down_within(pref, steps, allowed)

        # Fit the call under the task ceiling and remaining budget.
        cap = min(self.task_ceiling_usd, b.remaining, self.org.remaining)
        while self.price(tier, est_input_tokens, est_output_tokens) > cap:
            nxt = self._step_down_within(tier, 1, allowed)
            if nxt == tier:
                break
            tier = nxt
        cost = self.price(tier, est_input_tokens, est_output_tokens)
        if cost > cap:
            return Decision(
                False, None, None, pref, True,
                "estimated cost exceeds ceiling at every permitted tier", None, interval, data_class=dc,
            )
        t = self.tiers[tier]
        out_price = t["out"] / 1_000_000
        max_out = None
        if out_price > 0:
            in_cost = est_input_tokens * t["in"] / 1_000_000
            max_out = max(64, int((cap - in_cost) / out_price))
        reason = "on pace" if steps == 0 else f"pace {p:.2f}x: down {steps} tier(s)"
        if tier != pref and dc == "confidential" and self.confidential_policy != "unrestricted" and pref not in allowed:
            reason += "; confidential data restricted to permitted tiers"
        if notes:
            reason += "; " + "; ".join(notes)
        hold = cost if reserve else 0.0
        if reserve:
            b.reserved_usd += hold
            self.org.reserved_usd += hold
        return Decision(True, tier, t["model"], pref, tier != pref, reason, max_out, interval,
                        reservation_usd=hold, data_class=dc)

    def _step_down_within(self, tier: str, steps: int, allowed: list[str]) -> str:
        """Move down ``steps`` tiers but only among permitted tiers; an unpermitted preferred tier snaps to the
        nearest permitted tier at or below it (else the most capable permitted tier)."""
        order = [n for n in TIER_ORDER if n in allowed]
        if tier in order:
            idx = order.index(tier)
        else:
            below = [n for n in order if TIER_ORDER.index(n) > TIER_ORDER.index(tier)]
            idx = order.index(below[0]) if below else len(order) - 1
        return order[min(len(order) - 1, idx + steps)]

    # ---- accounting -------------------------------------------------------

    def release(self, agent: str, reservation_usd: float) -> None:
        """Return an unused reservation (the upstream call failed)."""
        with self._lock:
            if agent in self.agents and reservation_usd > 0:
                self.agents[agent].reserved_usd = max(0.0, self.agents[agent].reserved_usd - reservation_usd)
                self.org.reserved_usd = max(0.0, self.org.reserved_usd - reservation_usd)

    def record(self, agent: str, cost_usd: float, meta: dict | None = None, reservation_usd: float = 0.0) -> None:
        # Upstream-reported cost is untrusted: a NaN, infinity or negative value must not reduce recorded spend.
        cost_usd = float(cost_usd)
        if not math.isfinite(cost_usd) or cost_usd < 0:
            cost_usd = max(reservation_usd, 0.0)
        with self._lock:
            self.release(agent, reservation_usd)
            self.agents[agent].spent_usd += cost_usd
            self.org.spent_usd += cost_usd
            if self.ledger_path:
                row = {"ts": datetime.now(timezone.utc).isoformat(), "agent": agent,
                       "cost_usd": cost_usd, **(meta or {})}
                path = Path(self.ledger_path)
                new = not path.exists()
                with open(path, "a") as fh:
                    fh.write(json.dumps(row) + "\n")
                if new:
                    os.chmod(path, 0o600)

    def _replay(self, path: Path) -> None:
        for line in path.read_text().splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
                ts = datetime.fromisoformat(row["ts"])
                cost = float(row["cost_usd"])
                agent = row["agent"]
            except (ValueError, KeyError, TypeError):
                self.ledger_errors += 1  # a torn last line must not stop the governor from starting
                continue
            if ts < self.period_start or agent not in self.agents or not math.isfinite(cost) or cost < 0:
                continue
            self.agents[agent].spent_usd += cost
            self.org.spent_usd += cost
            if row.get("protected"):
                self.protected_spent[agent] = self.protected_spent.get(agent, 0.0) + cost

    def status(self, now: datetime | None = None, agent: str | None = None) -> dict:
        now = now or datetime.now(timezone.utc)
        with self._lock:
            items = {agent: self.agents[agent]} if agent in self.agents else self.agents
            return {
                "org": {"budget": self.org.monthly_usd, "spent": round(self.org.spent_usd, 4)},
                "agents": {
                    a: {
                        "budget": b.monthly_usd,
                        "spent": round(b.spent_usd, 4),
                        "pace": round(self.pace(a, now), 3),
                    }
                    for a, b in items.items()
                },
                "ledger_errors": self.ledger_errors,
            }
