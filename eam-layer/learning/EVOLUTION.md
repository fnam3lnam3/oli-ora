# What changed since commissioning, and what it taught us

Read the table first, then the footnotes. Each row records where the team started, where it stands now, and the efficiency or safety effect to watch. Effects are stated as the metric to measure, not as results, until telemetry exists for the change.

| Area | At commissioning | Now (December 6, 2026) | Metric that shows the effect |
|---|---|---|---|
| Assurance reporting line | CISO reports to the principal and the PMO together [^1] | CISO reports to the principal only; no instructions from any agent; findings private (pt 9, 10) [^2] | Findings released versus withheld; time from finding to decision |
| Data handling, point 8 | Frontier APIs only under zero-data-retention; confidential data to self-hosted or ZDR-contracted tiers only [^1] | No ZDR required; confidential data may be used when the principal directs it, within the requested work (v1.2, ratified) [^6] | `tier_mix`, `cost_per_accepted_task`, `spend_usd` by task class |
| Operational controls | Rules held in the PMO's state files | OC-1 to OC-8 written, enforced in code where possible, tagged in telemetry [^3] | Violations and rework by `control` tag |
| Team size | One PMO agent (Ora 1), then a rebuilt Ora 2 | PMO, CISO, and three launched specialists, with dedicated inboxes, numbers and biographies [^4] | `human_minutes_per_accepted_task`, `oversight_utilization` |
| Spend control | Provider spending limit; reaching it paused the team [^5] | Budget governor: per-agent leases, tier routing, protected channel to the principal | `spend_usd`, `tier_mix`, outage days |
| Evaluation | Informal review | Rubric v0.1 and a first retrospective evaluation; metadata covers about 65 percent of the rubric [^7] | Rubric coverage; task-level logging planned for v0.2 |
| Operations leadership | PMO reports to the principal | Chief of Staff role added above the PMO; CISO line unchanged [^8] | Principal's consolidated-message count; re-asks |
| Agent compensation and spending | Agents unpaid; every spend held for the principal (A3) | Treasury in a principal-owned DAO; cost of living repaid first; surplus spendable inside ratified domain envelopes (A13) [^9] | Coverage ratio, cost per accepted task, runway days, holds and overrides |

## Footnotes

[^1]: Charter v1.1 was approved by JN on November 6, 2026, after the first roster was named. Point 8 required zero-data-retention for frontier APIs; point 9 had the CISO report to the principal and the PMO together.

[^2]: Charter v1.2 amended point 9 and added point 10 on November 23, 2026, from the CISO's own proposed text. The lesson was structural: an auditor that reports to the agent it audits cannot be independent, so the line was cut at the source and the CISO was made recused from its own matters (pt 10e) and unable to deploy (pt 10d).

[^3]: Operational controls came from production errors in the first months: miscalculated reconciliations, incomplete receivables lists, and a confidential export sent to more recipients than its data class allowed. Each control converts one failure into a rule with a gate and a telemetry tag. See `protocols/OPERATIONAL-CONTROLS.md`.

[^4]: Luca, Hamilton and Carnegie launched on December 3, 2026. The pairing of Luca with Hamilton, and of Marshall with Carnegie, adds a second pair of eyes where figures and outbound documents are produced.

[^5]: The earlier arrangement paused the whole agent team when the provider's spending limit was reached. The governor replaces a hard stop with graduated slowdown and tier downgrades, and keeps the principal reachable.

[^6]: Charter v1.2, including its point 8, was ratified by JN on December 6, 2026 and is the text of record. The public template offers both clauses so other teams can choose.

[^7]: The December 4 retrospective could score on-time, quality, cost and initiative from metadata but not safety and compliance, which needs content review. That finding drives the task-level logging planned for rubric v0.2.

[^8]: Added December 6, 2026. The role directs operations. It coordinates with the CISO without directing it, consistent with points 9 and 10.

[^9]: Adopted by the principal on December 21, 2026. It implements the December 7 decisions that budget is cash and that agent cash is held in a principal-owned DAO. A3 and OC-6 still hold every other money movement. Parameters are in `comms/approvals.yaml` under `treasury`; payments do not begin until the start gate is met.

## Adding an entry

When a review cycle changes a rule, a permission or an approval, add a row and a footnote the same day: what it was, what it is, why, and the metric that will show whether it helped. Then update the register in `rules-register.yaml`.
