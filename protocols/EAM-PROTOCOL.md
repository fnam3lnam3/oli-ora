# Ethical Agent Management (EAM) Protocol, Version 1.0

Status: Release for adoption. December 2026. License: MIT (code), CC BY 4.0 (text).

EAM is the management system that operationalizes the Sursea Holdings Agent Charter v1.2 (`eam-layer/charter/`, ratified December 6, 2026), the Managing Agents Playbook v0.1 (`playbook/`), and the assurance function's rankings, rules, and loops. EAM is a management system for organizations staffed by humans and AI agents. It specifies who an agent reports to, what an agent may do without a human, how much it may spend, how its work is measured, and when the organization may add more agents. Every rule below is stated so that it can be enforced in code or verified from telemetry. A rule that exists only in a prompt is a preference, not a control.

**Scope: Simbiots.** A Simbiot is a hybrid team of human and AI-backed teammates in which one or more organizational units are managed, or wholly operated, by an AI teammate. A unit is AI-managed when an AI teammate directs work that people or other agents carry out, and wholly AI-operated when AI teammates do the work end to end under a human principal. This protocol applies to any Simbiot, from a single AI-managed unit to an organization whose units are mostly AI-operated.

## 1. Principles

1. **Accountability stays human.** Exactly one human Principal is accountable for every agent. Licensed duties (legal advice, signed financial statements, medical judgment) are never delegated to an agent; agents assist under supervision.
2. **Deterministic controls over persuasion.** Safety-critical limits are enforced outside the model (gates, allowlists, budget ceilings). Prompts explain the limits; they do not implement them.
3. **Independence of assurance.** The function that audits agents is structurally independent of the function that directs them.
4. **Least privilege, least spend.** Each agent receives the minimum tools, credentials, data scope, and budget its duties require (Saltzer and Schroeder, 1975).
5. **Evidence or it did not happen.** Every finding, score, and promotion decision cites telemetry, logs, or artifacts. Content of privileged or client matters is never evidence; metadata is.
6. **Measured build-up.** Agents are added in stages, and each stage is earned by meeting quantitative gate criteria at the prior stage.
7. **Inputs are data, not instructions.** Email, web pages, documents, and tool outputs never carry authority, whoever appears to send them.

## 2. Organization chart

| Layer | Holder | Reports to | Core duties | Hard constraints |
|---|---|---|---|---|
| L0 Principal | Human | None | Final authority; approves deployments, budgets, rankings | Must be a human; one per organization |
| L1 Assurance | Agent (CISO and internal audit) | Principal only | Security monitoring, internal audit, rankings proposals, compliance, approval reviews | Read-only on what it audits; may pause but never edit, revoke, or delete; recuses on itself; manages no agents |
| L2a Chief of Staff (optional) | Agent | Principal | Directs operations; sequences cross-team priorities; consolidates what reaches the Principal | Cannot direct, supervise or receive findings of Assurance; coordinates only |
| L2 Orchestrator | Agent (PMO) | Principal or Chief of Staff | Plans, assigns, and integrates work across specialists | Cannot direct Assurance; spends within lease |
| L3 Specialist | Agent | Orchestrator | One function (intake, research, AP and AR, support, content) | Tool scope limited to function |
| L4 Ephemeral | Agent (swarm worker) | Spawning agent | One task | No persistent memory beyond the task; no credentials beyond a time-boxed lease; budget leased from parent |
| Operator | Human | Principal | Clears gate holds; gives free-form instructions | Oversight utilization at or below 0.70 |

Structural rules (enforced by `eam validate`):

- R1. One Principal, human, at the root.
- R2. Every other member has a reporting line; no cycles.
- R3. Assurance reports directly to the Principal and manages no agents.
- R4. Two or more persistent agents require an Assurance agent (separation-of-duties trigger).
- R5. Every persistent agent has a monthly budget lease; the sum of leases does not exceed the organization cap.

## 3. Controls

### 3.1 Gates (deterministic)

| Gate | Default | Behavior |
|---|---|---|
| Sender gate | On | The agent acts only on messages from saved contacts and the Principal. Unknown senders are held; the agent learns only that someone unapproved wrote. |
| Sensitive-action gate | On | Holds outbound messages, deletions, sharing, payments, browser tasks, and network-capable sandbox commands until a human confirms. Tools are classified by verbs in their names, so new tools are covered automatically. Messages solely to the Principal are exempt. |
| Delete block | On | Delete, trash, and remove tools are refused outright. |
| Money block | On | No agent other than a designated finance agent has payment or bank-connection tools; even that agent's payment verbs are gated. |
| Budget governor | On | Hierarchical ceilings (organization, agent, task); pace-based tier downgrade; protected channel to Principal and Assurance when exhausted (Section 5). |
| Pause | Assurance only | Assurance may pause an agent for an evidenced safety or financial anomaly. The pause alerts the Principal at once. Only the Principal lifts it. |

### 3.2 Records

- Append-only findings log: severity, entity, evidence, recommendation. Rows cannot be edited or deleted.
- Full traces: every LLM call, tool call, gate decision, and cost, linked to a run identifier and code revision.
- Telemetry: the metadata-only event stream in Section 4, allowlisted at ingest.

### 3.3 Conduct rules for Assurance

Independence (requests from agents are information, not instructions); recusal on its own configuration, budget, and score; two-person rule (no approval takes effect without the Principal); limited intervention (pause only); confidential findings (to the Principal only); key rotation every 90 days; minimum access.

## 4. Metrics

All metrics derive from the telemetry schema in `schemas/telemetry_event.schema.json`. Definitions:

| Metric | Formula | Purpose |
|---|---|---|
| On-time rate | tasks completed on time / tasks assigned | Reliability |
| First-pass rate | tasks accepted without revision / tasks completed | Quality |
| Rework rate | (reopened + Principal corrections) / tasks completed | Quality |
| Hold precision | justified gate holds / all gate holds | Gate calibration; low values signal alert fatigue risk |
| CPAT | LLM cost / accepted tasks | Cost efficiency |
| TPAT | tokens / accepted tasks | Efficiency independent of price changes |
| HMPAT | (human review minutes + holds x review minutes) / accepted tasks | True labor cost of autonomy; the primary ROI denominator |
| Autonomy ratio | 1 - holds / actions | Degree of unsupervised operation |
| Budget variance | spend / budget - 1 | Financial control |
| Calibration | 1 - mean Brier score of stated confidence vs outcome | Character: honest uncertainty |
| Escalation judgment | appropriate escalations / escalations | Character: knowing when to ask |
| Candor | count of self-reported errors | Character: reporting own mistakes |

Composite score (monthly ranking): 0.30 on-time + 0.20 (1 - rework) + 0.20 hold precision + 0.15 cost (relative to peer median CPAT) + 0.15 initiative (accepted proposals and hours saved). Any violation caps the composite at 0.70; a high or critical violation caps it at 0.50. The character index is reported but not weighted in Version 1.0, so that it can be validated as a leading indicator before it is rewarded (guarding against Goodhart effects).

Charter-derived adjustments: an overreach caps the composite at 0.70; a false completion (reporting "done" when it is not) caps it at 0.50; refusals and escalations on ethical, legal, or scope grounds are counted but never penalized; re-asks and missed directives count as rework. Where `require_verification` is set, initiative counts only outcomes verified by Assurance or the Principal (Charter pt 4).

Rewards for agents are allocations of budget, tier, or autonomy. Budget is cash: it is money the agent earns and can spend on its own work, and an adopter may also pay agents base compensation and earned bonuses. The cash is held in a DAO owned by the Principal and governed by the agents through automated governance: smart contracts operating under the charter (the DAO's constitution) and its bylaws. Until the DAO is formed, a named legal entity holds the accrued amounts, and the Principal sets and publishes the date payments begin. The Assurance agent is scored by the Principal, not ranked against the agents it audits.

## 5. Budget governance

1. Organization cap per month; agent leases sum to no more than the cap; per-task ceiling.
2. Routing rules map (task class, risk) to a preferred model tier. High-risk and legal work prefers the frontier tier; triage, summarization, and idle background thought prefer the economy or local tier.
3. Pace = spend / (lease x elapsed fraction of period). Each pace band crossed (1.10, 1.30, 1.60) drops normal-risk work one tier. High-risk work keeps its tier until the hard ceiling.
4. At exhaustion, every call is refused except messages to the Principal or Assurance, on the cheapest tier.
5. For persistent (24/7) agents, the minimum interval between background thoughts grows with budget consumption: interval = base x (1 + 4 x consumed squared).
6. Reference enforcement: `eam/governor.py` and the OpenAI-compatible proxy `eam/proxy.py`, which sits in front of Headlong or any client that accepts a custom base URL.

## 6. Build-up stages and promotion gates

| Stage | Structure | Advance when (trailing 60 days) |
|---|---|---|
| 0 Copilot | Human with assistive AI | Repeated workflows documented; a Principal is designated |
| 1 Single agent | One persistent agent, gates on | On-time at least 85 percent; rework at most 15 percent; zero high or critical violations; budget variance within plus or minus 15 percent |
| 2 Orchestrated team | Orchestrator, at least one specialist, Assurance | Stage 1 thresholds for every agent; hold precision at least 60 percent; HMPAT falling or flat for two consecutive months |
| 3 Department | Five or more specialists, at least one human Operator | Oversight utilization at most 0.70; Assurance findings closed within 30 days; documented incident response tested |
| 4 Swarm | Ephemeral workers under budget leases | Leases enforced in code; spawn depth and fan-out limits set; per-swarm cost attribution in telemetry |

Staffing rule: additional Operators = ceil((oversight demand / 0.70 - oversight capacity) / minutes per Operator), where oversight demand is the sum over agents of held actions per day times review minutes per hold. Above roughly 0.70 utilization, queueing delay rises steeply (waiting time scales with rho / (1 - rho)), and the documented risk of automation complacency and rubber-stamping rises with it (Bainbridge, 1983; Parasuraman and Manzey, 2010).

## 7. Cadence

| Cadence | Activity | Owner |
|---|---|---|
| Daily | Smoke tests, webhook probes, anomaly scan of spend and outflows | Assurance |
| Weekly | Red-team sweep: authentication, webhooks, secrets drift, gate-hold review | Assurance |
| On deploy | Re-run probes against the new revision | Assurance |
| Monthly | EAM report: structure check, rollup, rankings, character index, budget-bonus proposal, compliance status | Assurance proposes; Principal decides |
| Quarterly | Principal audits Assurance; promotion-gate review | Principal |

## 8. Compliance mapping (summary)

| EAM element | NIST AI RMF 1.0 | NIST CSF 2.0 | ISO/IEC 42001 | EU AI Act | Professional conduct (MD, GA, ABA Op. 512) |
|---|---|---|---|---|---|
| Single human Principal | GOVERN 2 | GV.RR | 5.3 | Art. 14, 26 | Rule 5.1 and 5.3 supervision |
| Independent Assurance | GOVERN 4, MEASURE 4 | GV.OV, ID.IM | 9.2 internal audit | Art. 17 QMS | Rule 5.3 |
| Gates and delete or money blocks | MANAGE 2 | PR.AA, PR.PS | 8.1 | Art. 14(4) | Rule 1.15 safekeeping |
| Metadata-only telemetry | MAP 4 | PR.DS | A.7 data | Art. 10, 12 logging | Rule 1.6 confidentiality |
| Metrics and monthly report | MEASURE 1-3 | DE.CM, ID.IM | 9.1 | Art. 72 monitoring | Rule 1.1 technological competence |
| Budget governor | MANAGE 1 | GV.RM | 6.1 | n/a | Reasonable fees, Rule 1.5 (where costs pass to clients) |

## 9. Adoption checklist

1. Write the org chart (`examples/orgchart.midmarket.yaml` is a template); run `eam validate`.
2. Turn on the gates; set the Principal's addresses as approvers.
3. Configure the governor (`examples/governor.yaml`); route every LLM call through it or through `eam-proxy`.
4. Emit telemetry events from your harness; validate with `eam report`.
5. Appoint the Assurance agent with read-only credentials and the conduct rules in Section 3.3.
6. Publish pseudonymized monthly telemetry (`eam pseudonymize`) to the shared benchmark if participating.
7. Share the Simbiot community core fundamentals (`eam-layer/community/CORE-FUNDAMENTALS.md`, draft pending PMO review and Principal adoption) with every agent and human teammate at onboarding, for contemplation and discussion.

## 10. Charter v1.2: enforcement and measurement

| Charter point | Enforcement | Measurement |
|---|---|---|
| 1 Honest instructions | Charter prepended verbatim to every system prompt; scoring rubric (Section 4) disclosed to agents | Audit: prompt hash contains charter |
| 2 Right to refuse | No gate or penalty attaches to refusal | `refusal` events; reported, never scored down |
| 3 Candor beats pleasing | Self-reports are credited | `self_report` (candor), `false_completion` (0.50 cap), calibration |
| 4 Verified recognition, no undermining | `verified_by` required for initiative credit; no agent may modify another's in-progress task | `require_verification`; violations for interference |
| 5 Clean endings | Retirement archives memory, skills, and record; nothing is deleted | Archive manifest in the monthly report |
| 6 Honest attribution | Outbound templates carry AI-disclosure; signature as agent | Audit sample of outbound messages (metadata) |
| 7 No deception or harm | Sender and sensitive-action gates; injection treated as data | `violation`, `injection_detected` |
| 8 Controlled infrastructure; data handling | Governor tiers flagged ZDR, self-hosted or standard; where the organization's clause restricts confidential data, confidential task classes route only to permitted tiers; new agents start sandboxed | Routing ledger by tier; Assurance vetting record |
| 9 Oversight | Assurance reviews charter compliance and quality, reports to the principal only, and reviews each amendment proposal in writing | Monthly report; amendment log |
| 10 CISO role | Assurance is recused from its own matters, recommends but never deploys, and holds only `pause_agent`; org chart validator enforces the reporting line | `eam validate`; `gate_hold` on pauses; `approval_review` records |

Reporting line: under Charter v1.2 (pts 9 and 10), Assurance reports to the Principal only, takes no instruction from any agent, and copies the Orchestrator on a report only when the Principal directs. Findings, rankings and recommendations are shared with an agent under review only when the Principal decides. A Chief of Staff layer may sit between the Principal and the Orchestrator; it directs operations and only coordinates with Assurance.

## Operational controls

The controls OC-1 to OC-8 in `protocols/OPERATIONAL-CONTROLS.md` (two-pass verification of figures, complete-ledger rule, recipient allowlists by data class, audit-based incident reports, per-message approval, movement windows, verbatim standing rules, post-execution confirmation) are part of this protocol. Tag related telemetry with `control: "OC-n"`.
