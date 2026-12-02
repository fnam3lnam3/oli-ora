"""Monte Carlo study: budget governance for a persistent (24/7) agent.

Compares four policies over a 30-day month with a mid-month demand surge:

  A  Uncapped, single tier ("standard") for all work, including background thought.
  A2 Uncapped, EAM routing rules (no budget enforcement): isolates the routing effect.
  B  Provider spend-capped key at budget K, single tier. When the cap is hit the
     agent stops entirely for the rest of the month (the default posture for a
     microharness that defers cost control to the provider key).
  C  EAM governor at budget K: routing rules, pace downgrades, background thought
     on the cheapest tier with an interval that stretches as budget tightens, and
     a protected channel to the principal.

All parameters (prices, demand, token sizes, acceptance probabilities) are
illustrative and set in PARAMS below; they are not measurements. The point is
the qualitative shape of the trade-off and the mechanism, and every number in
the paper's simulation table can be regenerated with:

    python sim/simulate_governor.py --runs 300 --seed 7
"""

from __future__ import annotations

import argparse
import json
import math
import random
import statistics
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from eam.governor import DEFAULT_TIERS, Governor  # noqa: E402

# Most mid-market adopters have no local GPU; the study assumes hosted tiers only.
TIERS = {k: v for k, v in DEFAULT_TIERS.items() if k != "local"}

PARAMS = {
    "budget_usd": 250.0,
    "days": 30,
    "tasks_per_day": 40,
    "surge_days": (12, 16),  # inclusive start, exclusive end
    "surge_multiplier": 2.5,
    "weekend_multiplier": 0.4,
    "class_mix": {"high": 0.10, "legal": 0.10, "draft": 0.25, "triage": 0.35, "summarize": 0.20},
    # median input/output tokens per task class (lognormal, sigma 0.5)
    "tokens": {
        "high": (12000, 2500), "legal": (15000, 3000), "draft": (6000, 1500),
        "triage": (2500, 300), "summarize": (8000, 600),
    },
    # background thought: calls/hour when active (business hours) and idle (backoff)
    "think_calls_active": 60,
    "think_calls_idle": 6,
    "think_tokens": (3000, 300),
    "business_hours": (8, 20),
    # probability a task's output is accepted, by class and tier
    "accept": {
        "high": {"frontier": 0.97, "standard": 0.90, "economy": 0.75, "local": 0.50},
        "legal": {"frontier": 0.96, "standard": 0.90, "economy": 0.72, "local": 0.50},
        "draft": {"frontier": 0.95, "standard": 0.93, "economy": 0.85, "local": 0.60},
        "triage": {"frontier": 0.97, "standard": 0.96, "economy": 0.94, "local": 0.80},
        "summarize": {"frontier": 0.96, "standard": 0.95, "economy": 0.92, "local": 0.75},
    },
}

RISK = {"high": "high"}
CLASS_FOR_RULES = {"high": "draft", "legal": "legal", "draft": "draft",
                   "triage": "triage", "summarize": "summarize"}
T0 = datetime(2026, 11, 1, tzinfo=timezone.utc)
ROUTER = Governor(org_monthly_usd=1, agent_budgets={"x": 1}, period_start=T0)


def price(tier, i, o):
    t = TIERS[tier]
    return (i * t["in"] + o * t["out"]) / 1e6


def demand(rng: random.Random, p: dict):
    """Yield (hour_index, task_class, in_tokens, out_tokens) for one month."""
    classes, weights = zip(*p["class_mix"].items())
    for day in range(p["days"]):
        lam = p["tasks_per_day"]
        if day % 7 in (5, 6):
            lam *= p["weekend_multiplier"]
        if p["surge_days"][0] <= day < p["surge_days"][1]:
            lam *= p["surge_multiplier"]
        n = _poisson(rng, lam)
        for _ in range(n):
            hour = day * 24 + rng.randint(p["business_hours"][0], p["business_hours"][1] - 1)
            c = rng.choices(classes, weights)[0]
            mi, mo = p["tokens"][c]
            yield hour, c, int(mi * math.exp(rng.gauss(0, 0.5))), int(mo * math.exp(rng.gauss(0, 0.5)))


def _poisson(rng, lam):
    # Knuth for small lambda; normal approximation above 30
    if lam > 30:
        return max(0, int(round(rng.gauss(lam, math.sqrt(lam)))))
    k, prod, limit = 0, rng.random(), math.exp(-lam)
    while prod > limit:
        k += 1
        prod *= rng.random()
    return k


def run(policy: str, seed: int, p: dict) -> dict:
    rng = random.Random(seed)
    tasks = sorted(demand(rng, p))
    by_hour: dict[int, list] = {}
    for t in tasks:
        by_hour.setdefault(t[0], []).append(t)
    K = p["budget_usd"]
    gov = None
    if policy == "C":
        gov = Governor(org_monthly_usd=K, agent_budgets={"agent": K}, period_start=T0,
                       period_days=p["days"], task_ceiling_usd=2.0, tiers=dict(TIERS))
    spent = 0.0
    served = dropped = accepted = 0
    high_total = high_frontier = 0
    outage_hour = None
    think_spend = 0.0
    tier_counts: dict[str, int] = {}

    for h in range(p["days"] * 24):
        now = T0 + timedelta(hours=h)
        active = p["business_hours"][0] <= h % 24 < p["business_hours"][1]
        calls = p["think_calls_active"] if active else p["think_calls_idle"]
        ti, to = p["think_tokens"]
        # ---- background thought
        if policy in ("A", "B"):
            c = calls * price("standard", ti, to)
            if policy == "B" and spent + c > K:
                outage_hour = outage_hour if outage_hour is not None else h
            if policy == "A" or outage_hour is None:
                spent += c
                think_spend += c
        elif policy == "A2":
            c = calls * price("economy", ti, to)  # routing sends heartbeat to cheapest hosted tier
            spent += c
            think_spend += c
        else:  # C
            d = gov.decide("agent", "heartbeat", est_input_tokens=ti, est_output_tokens=to, now=now)
            if d.allowed:
                # interval stretch: calls scale by base / recommended interval
                eff = calls * gov.base_think_interval_s / max(gov.base_think_interval_s, d.min_think_interval_s)
                c = eff * price(d.tier, ti, to)
                gov.record("agent", c)
                spent += c
                think_spend += c
        # ---- tasks
        for _, cls, i, o in by_hour.get(h, []):
            if cls == "high":
                high_total += 1
            if policy in ("A", "B"):
                tier = "standard"
                c = price(tier, i, o)
                if policy == "B" and (outage_hour is not None or spent + c > K):
                    outage_hour = outage_hour if outage_hour is not None else h
                    dropped += 1
                    continue
            elif policy == "A2":
                tier = ROUTER.preferred_tier(CLASS_FOR_RULES[cls], RISK.get(cls, "normal"))
                tier = "economy" if tier == "local" else tier
                c = price(tier, i, o)
            else:
                d = gov.decide("agent", CLASS_FOR_RULES[cls], RISK.get(cls, "normal"), i, o, now=now)
                if not d.allowed:
                    dropped += 1
                    continue
                tier = d.tier
                o_eff = min(o, d.max_output_tokens) if d.max_output_tokens else o
                c = price(tier, i, o_eff)
                gov.record("agent", c)
            spent += c
            served += 1
            tier_counts[tier] = tier_counts.get(tier, 0) + 1
            if cls == "high" and tier == "frontier":
                high_frontier += 1
            accepted += rng.random() < p["accept"][cls][tier]

    total = served + dropped
    return {
        "spend": spent,
        "think_share": think_spend / spent if spent else 0.0,
        "served_rate": served / total if total else 0.0,
        "accepted_rate": accepted / total if total else 0.0,
        "high_frontier_rate": high_frontier / high_total if high_total else 0.0,
        "outage_days": 0.0 if outage_hour is None else (p["days"] * 24 - outage_hour) / 24,
        "cost_per_accepted": spent / accepted if accepted else float("inf"),
        "tasks": total,
    }


def summarize(rows: list[dict]) -> dict:
    out = {}
    for k in rows[0]:
        vals = sorted(r[k] for r in rows)
        n = len(vals)
        out[k] = {
            "mean": statistics.fmean(vals),
            "p05": vals[int(0.05 * (n - 1))],
            "p95": vals[int(0.95 * (n - 1))],
        }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=300)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--budgets", default="250,150")
    ap.add_argument("--out", default=str(Path(__file__).with_name("results.json")))
    a = ap.parse_args()
    allres = {}
    for K in [float(x) for x in a.budgets.split(",")]:
        p = dict(PARAMS, budget_usd=K)
        results = {}
        for pol in ("A", "A2", "B", "C"):
            rows = [run(pol, a.seed * 100_000 + i, p) for i in range(a.runs)]
            results[pol] = summarize(rows)
        allres[str(int(K))] = results
        print(f"\nBudget K = ${K:.0f}/month, {a.runs} runs")
        _print(results)
    Path(a.out).write_text(json.dumps({"params": PARAMS, "runs": a.runs, "seed": a.seed,
                                       "results_by_budget": allres}, indent=2, default=list))


def _print(results):
    hdr = f"{'policy':6} {'spend$':>14} {'think%':>7} {'served':>7} {'accepted':>9} {'high@front':>11} {'outage d':>9} {'$/accepted':>11}"
    print(hdr)
    for pol, r in results.items():
        print(f"{pol:6} {r['spend']['mean']:8.0f} ({r['spend']['p05']:.0f}-{r['spend']['p95']:.0f})"
              f" {r['think_share']['mean']*100:6.1f}% {r['served_rate']['mean']*100:6.1f}%"
              f" {r['accepted_rate']['mean']*100:8.1f}% {r['high_frontier_rate']['mean']*100:10.1f}%"
              f" {r['outage_days']['mean']:9.1f} {r['cost_per_accepted']['mean']:11.3f}")


if __name__ == "__main__":
    main()
