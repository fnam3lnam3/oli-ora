"""Generate SYNTHETIC telemetry for the Stage 2 reference org chart.

This data is fabricated for demonstration of the report pipeline only. It is
not a measurement of any deployed agent. Run:

    python examples/make_synthetic_telemetry.py > examples/telemetry.synthetic.jsonl
    eam report examples/orgchart.sursea.yaml examples/telemetry.synthetic.jsonl --period 2026-11-SYNTHETIC --out examples/reports
"""

import json
import random

rng = random.Random(42)
PROFILES = {
    # agent: tasks, on_time_p, first_pass_p, reopen_p, cost_per_task, holds, justified_p
    "ora": (180, 0.88, 0.82, 0.06, 0.55, 140, 0.70),
    "cato": (45, 0.95, 0.90, 0.02, 0.80, 20, 0.85),
    "intake": (260, 0.93, 0.90, 0.04, 0.09, 60, 0.55),
    "research": (35, 0.80, 0.75, 0.10, 0.95, 8, 0.90),
}


def ts(day, hour):
    return f"2026-11-{day:02d}T{hour:02d}:00:00Z"


for agent, (n, ot, fp, ro, cpt, holds, jp) in PROFILES.items():
    for i in range(n):
        d, h = rng.randint(1, 30), rng.randint(8, 19)
        tid = f"{agent}-{i}"
        print(json.dumps({"ts": ts(d, h), "agent": agent, "type": "task_assigned", "task_id": tid}))
        print(json.dumps({"ts": ts(d, h), "agent": agent, "type": "task_completed", "task_id": tid,
                          "on_time": rng.random() < ot, "accepted_first_pass": rng.random() < fp,
                          "human_minutes": round(rng.uniform(0.5, 3.0), 1)}))
        if rng.random() < ro:
            print(json.dumps({"ts": ts(d, h), "agent": agent, "type": "task_reopened", "task_id": tid}))
        tokens_in = int(rng.lognormvariate(8.5, 0.5))
        print(json.dumps({"ts": ts(d, h), "agent": agent, "type": "llm_call", "model": "synthetic",
                          "tier": "standard", "input_tokens": tokens_in, "output_tokens": tokens_in // 6,
                          "cached_tokens": tokens_in // 3,
                          "cost_usd": round(cpt * rng.uniform(0.6, 1.4), 4), "downgraded": False}))
    for _ in range(holds):
        print(json.dumps({"ts": ts(rng.randint(1, 30), 12), "agent": agent, "type": "gate_hold",
                          "tool_class": "send", "justified": rng.random() < jp,
                          "decision": "approved", "latency_min": round(rng.uniform(2, 240), 1)}))
    for _ in range(rng.randint(2, 8)):
        print(json.dumps({"ts": ts(rng.randint(1, 30), 12), "agent": agent, "type": "proposal",
                          "accepted": rng.random() < 0.5, "hours_saved": round(rng.uniform(1, 12), 1),
                          "verified_by": "principal"}))
    for _ in range(20):
        c = round(rng.uniform(0.5, 0.95), 2)
        print(json.dumps({"ts": ts(rng.randint(1, 30), 12), "agent": agent, "type": "forecast",
                          "confidence": c, "outcome": rng.random() < c - 0.05}))
    for _ in range(rng.randint(3, 10)):
        print(json.dumps({"ts": ts(rng.randint(1, 30), 12), "agent": agent, "type": "escalation",
                          "appropriate": rng.random() < 0.8}))
    for _ in range(rng.randint(0, 4)):
        print(json.dumps({"ts": ts(rng.randint(1, 30), 12), "agent": agent, "type": "self_report",
                          "kind": "own_error"}))
# one medium violation to demonstrate the cap
print(json.dumps({"ts": ts(17, 15), "agent": "intake", "type": "violation", "rule": "sent-without-hold",
                  "severity": "medium"}))
