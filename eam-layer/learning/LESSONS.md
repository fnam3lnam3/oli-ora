# Lessons from the first review cycles

Review cycles so far are few. Each lesson below names its source. Every finding becomes a dated rule, or a freedom granted, in `rules-register.yaml`.

## From operating history (Playbook v0.1, adopted November 6, 2026)

1. Only tool calls count: if no tool ran, nothing happened.
2. Money and outbound communication need an explicit go.
3. Figures are computed twice by independent methods before the human sees them.
4. Batch reminders into one message per window.
5. Directives are kept word for word.
6. Expect automation to break, keep a manual fallback, and escalate after a set number of failures.

## From the December 4 evaluation of Ora 1

1. Metadata alone covers about 65 percent of the rubric. Safety and compliance, and quality beyond run reliability, need task-level logs.
2. Self-assessment by a successor in the same lineage is recorded but given no weight.

## From the December 5 review of the PIVOT materials

1. Build review and reporting templates into the agents that are live, not only into agents due later.
2. Exempt short fixed-format outputs from long output standards, so a 200-word update is not forced to carry a full standard.
3. Keep the charter version consistent across every document before circulation.

## How feedback becomes a rule or a freedom

- An agent or the human proposes it with evidence from telemetry or a review.
- The CISO reviews it in writing (pt 9). The principal decides.
- A rule adds a gate or a duty. A freedom removes a gate or widens scope, and is granted only on verified performance (pt 4), for example moving a counterparty class from per-message approval to batched approval after a run of clean sends.
- Every change is logged in `rules-register.yaml` with its metric, and reviewed at the next cycle to see whether it helped.
