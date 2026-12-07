# Lessons and changes seen from the PC session (December 1 to 6, 2026)

Sanitized companion to `LESSONS.md` and `EVOLUTION.md`. Proposed rules are candidates only until the CISO reviews them and the principal decides.

## Changes since commissioning (November 21 to December 6)

| Date | Change | Why |
|---|---|---|
| Nov 21 | Cato commissioned as CISO on the shared backend, its own configuration, inbox and number | Fastest start; separate code and hosting proposed for later |
| Nov 23 | Charter pt 9 amended and pt 10 added from Cato's text | Auditor independence |
| Dec 3 | Luca, Hamilton, Carnegie launched | First specialists |
| Dec 4 | Agent identities and texting registrations moved under the Enki entity | Keep the agent business apart from the principal's consulting firm |
| Dec 4 | Payroll access: Hamilton admin with an approval rule; Cato view-only | Payroll moves money; principal keeps approval, Cato audits |
| Dec 4 | Instinct 1 (control) and Instinct 2 (EAM) added on a third-party platform | Control arm for the research comparison |
| Dec 5 | Agents moved from Opus 5.5 to a Sonnet-class setting; runtime caching fix pushed | Spend spike, see incident below |
| Dec 6 | Charter v1.2 ratified | Text of record |

## Incident: December 4 to 5 model spend spike

- About $450 in two days; the provider workspace budget was exceeded and every agent was blocked.
- **Cause:** after the move to Opus 5.5 on December 1, the runtime added a temporary message after each tool result, and the only cache marker sat on that message. Every call paid the cache-write price and nothing was read back. Cache share fell from 70 to 83 percent to 0 to 2 percent.
- **Contributing:** one model for all work; 40,000 to 64,000 tokens per call; runs of up to 50 calls; about 2,400 failed starts in 48 hours retrying without back-off after budget errors.
- **Lesson:** the router was not the cost; tokens were. A self-built router would save only the purchase fee.

## Other lessons

1. A pushed runtime change is not deployed. Agents are pinned to one runtime version and move one at a time, with a trial on one agent first.
2. Memory was lost on every run from November 6 until the persistence fix, because each run started on a blank sandbox.
3. Check the live agent instructions, not a file label, before saying which charter is in force. A "draft" header was stale.
4. Rules that a platform cannot enforce (payroll approval) live only in instructions and need audit coverage.
5. Keep the control arm clean: no EAM material to the control agent.

## Proposed rules (candidates)

- P-1: After any model or runtime change, verify cache share above 70 percent on one agent before waking the rest. Metric: cache share.
- P-2: Stop retrying on budget or credit errors; wait and tell the principal once. Metric: failed starts per day.
- P-3: Cap tool results (about 8,000 characters, fetch more on request) and calls per run (about 15), with a per-run dollar ceiling. Metric: tokens per call, cost per run.
- P-4: Cheap model by default for scheduled check-ins, escalate for real work. Metric: cost per accepted task.
- P-5: Per-agent capped keys with daily caps. Metric: spend by agent.
- P-6: Wake on events and due dates, not timers. Metric: idle wakes per day.
- P-7: Every live agent, including the orchestrator and the CISO, carries the charter text. Metric: charter coverage.

## Proposed operator liberty

- Build and troubleshooting run in a developer session billed to a subscription, not through agents. Adopted in practice on December 5.

## Workstation files referenced by path only

Not copied because they contain contacts, identifiers, credentials guidance or licensed-runtime detail: `AGENT_ROSTER.md`, `AGENT_COST_RULES.md`, `CATO_PREP.md`, `ORA_HANDOFF.md`, `EAM_KICKOFF_CHANGES_2026-12-04.md`, `OPENROUTER_SPEND_PLAN.md`, all under the principal's `ora-source` folder. `CHARTER_v1.2_DRAFT.md` matches `charter/SURSEA-AGENT-CHARTER-v1.2.md` word for word; no newer charter file exists on the workstation.
