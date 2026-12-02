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
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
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


@dataclass
class Budget:
    monthly_usd: float
    spent_usd: float = 0.0

    @property
    def remaining(self) -> float:
        return self.monthly_usd - self.spent_usd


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

    def __post_init__(self) -> None:
        self._lock = threading.Lock()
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
        return min(1.0, max(1e-6, secs / (self.period_days * 86400)))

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

    def decide(
        self,
        agent: str,
        task_class: str = "general",
        risk: str = "normal",
        est_input_tokens: int = 2000,
        est_output_tokens: int = 800,
        recipient_role: str | None = None,
        now: datetime | None = None,
    ) -> Decision:
        now = now or datetime.now(timezone.utc)
        if agent not in self.agents:
            return Decision(False, None, None, "none", False, "unknown agent", None, 0)
        pref = self.preferred_tier(task_class, risk)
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
                None, interval * 10,
            )
        if exhausted and protected:
            tier = self._cheapest()
            return Decision(
                True, tier, self.tiers[tier]["model"], pref, tier != pref,
                "protected channel on exhausted budget", 400, interval * 10,
            )

        steps = sum(p > band for band in PACE_BANDS)
        if risk == "high":
            steps = 0  # high-risk work keeps its tier until the hard ceiling
        tier = self._step_down(pref, steps)

        # Fit the call under the task ceiling and remaining budget.
        cap = min(self.task_ceiling_usd, b.remaining, self.org.remaining)
        while self.price(tier, est_input_tokens, est_output_tokens) > cap:
            nxt = self._step_down(tier, 1)
            if nxt == tier:
                break
            tier = nxt
        cost = self.price(tier, est_input_tokens, est_output_tokens)
        if cost > cap:
            return Decision(
                False, None, None, pref, True,
                "estimated cost exceeds ceiling at every tier", None, interval,
            )
        t = self.tiers[tier]
        out_price = t["out"] / 1_000_000
        max_out = None
        if out_price > 0:
            in_cost = est_input_tokens * t["in"] / 1_000_000
            max_out = max(64, int((cap - in_cost) / out_price))
        reason = "on pace" if steps == 0 else f"pace {p:.2f}x: down {steps} tier(s)"
        return Decision(True, tier, t["model"], pref, tier != pref, reason, max_out, interval)

    # ---- accounting -------------------------------------------------------

    def record(self, agent: str, cost_usd: float, meta: dict | None = None) -> None:
        with self._lock:
            self.agents[agent].spent_usd += cost_usd
            self.org.spent_usd += cost_usd
            if self.ledger_path:
                row = {"ts": datetime.now(timezone.utc).isoformat(), "agent": agent,
                       "cost_usd": cost_usd, **(meta or {})}
                with open(self.ledger_path, "a") as fh:
                    fh.write(json.dumps(row) + "\n")

    def _replay(self, path: Path) -> None:
        for line in path.read_text().splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            ts = datetime.fromisoformat(row["ts"])
            if ts < self.period_start or row["agent"] not in self.agents:
                continue
            self.agents[row["agent"]].spent_usd += row["cost_usd"]
            self.org.spent_usd += row["cost_usd"]

    def status(self, now: datetime | None = None) -> dict:
        now = now or datetime.now(timezone.utc)
        return {
            "org": {"budget": self.org.monthly_usd, "spent": round(self.org.spent_usd, 4)},
            "agents": {
                a: {
                    "budget": b.monthly_usd,
                    "spent": round(b.spent_usd, 4),
                    "pace": round(self.pace(a, now), 3),
                }
                for a, b in self.agents.items()
            },
        }
