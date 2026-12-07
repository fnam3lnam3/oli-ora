---
title: "Ethical Agent Management: An Actionable Organizational Architecture, Budget Governance, and Performance Measurement for Human-Agent Teams"
author: "Juliana Neelbauer, Sursea Holdings LLC"
date: "December 2026. Version 1.0. Working paper; not peer reviewed."
---

# Abstract

Organizations are moving from AI assistants that answer questions to persistent agents that run continuously, hold credentials, spend money on inference, and act on behalf of their principals. Management science has no settled answer to the questions this raises: to whom an agent reports, what it may do without a human, how much it may spend, how its performance and character are measured, and when an organization may safely add more agents. Engineering frameworks for multi-agent systems address coordination among agents but treat governance, cost, and accountability as externalities. Governance frameworks such as the NIST AI Risk Management Framework and ISO/IEC 42001 specify outcomes but not an operating structure a small or mid-sized organization can run on Monday.

This paper introduces Ethical Agent Management (EAM), an open, code-enforced management system for human-agent organizations, and the Sursea Agent Charter (SAC), the constitutional layer it implements. EAM contributes: (1) a five-layer organizational chart with an independent assurance function and structural rules verifiable by software; (2) a staged build-up model with quantitative promotion gates and a queueing-theoretic rule for human operator headcount; (3) a performance and character scorecard whose penalties and protections are derived from the charter, including a hard cap for false reports of completion and an explicit exemption for refusals; (4) a hierarchical budget governor for persistent agents that routes work across model tiers by task class and risk, degrades gracefully under spending pressure, and preserves a protected channel to the human principal; and (5) a metadata-only telemetry schema and license boundary that let organizations running proprietary runtimes publish comparable performance data without exposing code, prompts, or client information.

We describe a reference deployment at a four-entity professional-services group operating an orchestrator agent and an independent CISO and audit agent. A Monte Carlo study of a 24/7 agent under a mid-month demand surge (300 runs per policy; illustrative parameters) finds that, at a $150 monthly budget, a provider-side spending cap of the kind recommended by current open-source microharnesses serves 37.4 percent of tasks and leaves the agent dark for a mean of 17.6 days, whereas the EAM governor serves 98.4 percent with no outage days and routes 97.9 percent of high-risk tasks to the frontier tier. We close with a pre-registered multi-site evaluation protocol, implications for professional responsibility and the labor market, and a curriculum module for management education. All code, schemas, and simulation inputs are released under open licenses.

# 1. Introduction

The first generation of enterprise AI was conversational: a human asked, a model answered, and the human acted. The second generation is agentic. Agents now read and send email, schedule meetings, reconcile accounts, draft legal documents, and operate around the clock. Open-source harnesses make continuous operation inexpensive to start; Headlong, released by the Laude Institute in 2026, runs an agent whose "rate of thinking backs off exponentially when nobody is talking to the agent," keeps its full trajectory in context at decaying resolution, and distills experience into reusable skills (Laude Institute, 2026). Production backends combine durable memory, tool adapters, scheduling, and tracing.

These capabilities change the unit of analysis. When an agent is persistent, holds credentials, and consumes a budget, it is no longer a tool used by an employee; it is closer to a member of the organization. It has a role, a scope of authority, a cost, a performance record, and the capacity to cause harm. The questions that follow are managerial before they are technical. Who is accountable for the agent? Who audits it, and is that auditor independent of the person who directs it? What may it do without approval? How much may it spend, and what happens when the money runs out? How do we know it is doing good work, and how do we know it is honest about the work it is not doing well? When may a five-person firm add a second agent, a fifth, or a swarm?

We call such an organization a Simbiot. A Simbiot is a hybrid team of human and AI-backed teammates in which one or more organizational units are managed, or wholly operated, by an AI teammate. A unit is AI-managed when an AI teammate directs work that people or other agents carry out, and wholly AI-operated when AI teammates do the work end to end under a human principal. EAM is a management system for Simbiots.

Three bodies of work bear on these questions, and none answers them. Multi-agent engineering frameworks (Wu et al., 2023; Hong et al., 2023; Qian et al., 2023) assign agents roles modeled on human organizations but optimize task completion, not accountability or cost. Governance frameworks (NIST, 2023; ISO/IEC, 2023; Regulation (EU) 2024/1689) specify what a responsible organization must achieve but leave the operating structure to the adopter. Organizational theory supplies the right concepts, including agency costs (Jensen and Meckling, 1976), span of control (Graicunas, 1937), separation of duties (Institute of Internal Auditors, 2020), and balanced performance measurement (Kaplan and Norton, 1992), but predates agents that act.

EAM is an attempt to close this gap with a system an organization can adopt directly. Its design commitments are that every rule be enforceable in code or verifiable from telemetry; that safety-critical limits sit outside the model, not in its prompt; that the function that audits agents be structurally independent of the function that directs them; that cost be governed as a first-class constraint rather than discovered on an invoice; and that measurement extend beyond output to character, because an agent that is productive but dishonest about its failures is more dangerous than one that is merely slow.

The contributions are as follows. Section 3 presents the EAM organizational architecture and its structural rules. Section 4 presents the build-up model and staffing rule. Section 5 defines the scorecard and its derivation from the charter. Section 6 specifies the budget governor. Section 7 describes the reference deployment and the license boundary that allows proprietary runtimes to report into a shared dataset. Section 8 reports the simulation study. Section 9 sets out a pre-registered multi-site evaluation. Sections 10 and 11 address societal and educational implications. Section 12 states limitations.

# 2. Related Work

**Organizational economics and design.** Jensen and Meckling (1976) frame the firm as a nexus of principal-agent relationships whose costs comprise monitoring, bonding, and residual loss. An AI agent sharpens each term: monitoring can be complete (every action traced) but attention to the traces is scarce; bonding is possible through code-level constraints; residual loss arises where the agent's objective, as specified, diverges from the principal's interest. Graicunas (1937) showed that the number of potential relationships a manager must track grows combinatorially with direct reports, motivating limits on span of control. Mintzberg (1979) distinguished the operating core, the strategic apex, the middle line, the technostructure, and support staff; EAM's layers map to these roles, with the assurance agent occupying a technostructure role that Mintzberg's taxonomy did not anticipate being automated.

**Internal control and audit.** The Institute of Internal Auditors' Three Lines Model (2020) separates management (first line), risk and compliance oversight (second), and independent assurance (third), with the third line reporting to the governing body. EAM's assurance layer adopts this independence requirement directly. Saltzer and Schroeder's (1975) principle of least privilege informs EAM's tool and credential scoping.

**Human factors.** Bainbridge (1983) identified the irony that automation leaves humans with the hardest and least practiced tasks, including monitoring for rare failures. Parasuraman and Manzey (2010) documented complacency and automation bias: operators who supervise reliable automation stop checking it. These findings motivate EAM's oversight-utilization ceiling and its measurement of hold precision as a guard against approval fatigue. Reason's (1990) layered-defense model informs the stacking of independent controls.

**Multi-agent systems.** Generative agents with memory and reflection (Park et al., 2023), conversational multi-agent frameworks (Wu et al., 2023), and role-based software teams (Hong et al., 2023; Qian et al., 2023) demonstrate that agents organized in human-like structures can complete complex tasks. Benchmarks increasingly measure long-horizon reliability: tau-bench evaluates tool-agent-user interaction under policy constraints (Yao et al., 2024), and Vending-Bench measures coherence of an agent operating a simulated business over extended periods (Backlund and Petersson, 2025). These works measure capability; EAM measures management outcomes, including cost, human time, and honesty, in production.

**Agent governance.** Shavit et al. (2023) proposed practices for governing agentic systems, including constraining action spaces, requiring approval for consequential actions, legibility of agent activity, automatic monitoring, attributability, and interruptibility. Chan et al. (2023) catalogued harms from increasingly agentic systems. Greshake et al. (2023) demonstrated indirect prompt injection, in which content an agent reads becomes an instruction it follows; EAM's rule that inputs are data, not instructions, and its sender gate are responses. Practitioner guidance increasingly favors simple, composable agent patterns over complex frameworks (Anthropic, 2024).

**Productivity evidence.** Field evidence shows large, uneven productivity effects of generative AI. Brynjolfsson, Li, and Raymond (2025) found a 14 percent average productivity gain among customer-support agents, concentrated among less experienced workers. Dell'Acqua et al. (2023) found that consultants using AI performed substantially better on tasks inside the model's capability frontier and worse on tasks outside it. EAM's routing rules and promotion gates operationalize this "jagged frontier": tasks are routed by class and risk, and autonomy is extended only where measured performance supports it.

**Governance standards and professional rules.** The NIST AI RMF 1.0 organizes risk management into Govern, Map, Measure, and Manage functions (NIST, 2023); the NIST Cybersecurity Framework 2.0 added a Govern function (NIST, 2024); ISO/IEC 42001 specifies an AI management system (ISO/IEC, 2023); the EU AI Act requires human oversight measures for high-risk systems (Regulation (EU) 2024/1689, art. 14). For lawyers, ABA Formal Opinion 512 (2024) applies the duties of competence, confidentiality, communication, supervision, and reasonable fees to generative AI; state analogues of Model Rules 1.1, 1.6, 5.1, and 5.3 govern supervision of nonlawyer assistance, including, in the prevailing view, AI agents. EAM is designed to be the operating layer beneath these requirements.

# 3. The EAM Organizational Architecture

## 3.1 Layers

EAM recognizes five layers and one human role.

| Layer | Holder | Reports to | Core duties | Hard constraints |
|---|---|---|---|---|
| L0 Principal | Human | None | Final authority; approves deployments, budgets, rankings | Exactly one; must be human |
| L1 Assurance | Agent | Principal only | Security monitoring, internal audit, rankings proposals, compliance, approval reviews | Read-only on what it audits; may pause but never edit, revoke, or delete; recuses on itself; manages no agents |
| L2 Orchestrator | Agent | Principal | Plans, assigns, integrates work | Cannot direct Assurance |
| L3 Specialist | Agent | Orchestrator | One function | Tools scoped to function |
| L4 Ephemeral | Agent | Spawning agent | One task | No persistent memory or credentials beyond a time-boxed lease |
| Operator | Human | Principal | Clears gate holds; instructs | Utilization at or below 0.70 |

The Principal is the accountable human. Licensed duties (legal advice, attestations, clinical judgment) are never delegated; agents produce drafts under supervision, consistent with Rule 5.3 obligations.

The Assurance layer is the principal structural innovation. In most agent deployments, the system that directs agents also evaluates them, which collapses the first and third lines of defense. EAM requires an audit agent that reports only to the Principal, sits outside the Orchestrator's chain of command, treats requests from other agents as information rather than instructions, recuses itself from anything concerning its own configuration, budget, or score, and holds a single intervention power: it may pause another agent on evidence of a safety or financial anomaly, which alerts the Principal immediately and can be lifted only by the Principal. Its findings are written to an append-only log that cannot be edited or deleted through the application layer.

## 3.2 Structural rules

The following rules are checked by software (`eam validate`):

- R1. Exactly one Principal, human, at the root.
- R2. Every other member has a reporting line; the reporting graph is acyclic.
- R3. Assurance reports directly to the Principal and manages no agents.
- R4. Two or more persistent agents require an Assurance agent. This is the separation-of-duties trigger: a single agent can be supervised directly by its Principal, but once agents can coordinate, delegate, or cover for one another, independent audit becomes necessary.
- R5. Every persistent agent holds a monthly budget lease, and the sum of leases does not exceed the organization's cap.

## 3.3 Deterministic controls

EAM distinguishes controls from preferences. A rule implemented only in a system prompt is a preference: it can be argued away by injected content, forgotten under long context, or misapplied. A control is enforced outside the model. The reference deployment implements:

- **Sender gate.** The agent acts only on messages from saved contacts and the Principal. Messages from unknown senders are held; the agent is told only that an unapproved sender wrote, without the text, which removes the injection vector while preserving awareness.
- **Sensitive-action gate.** Outbound messages, deletions, sharing, payments, browser tasks, and network-capable sandbox commands are held for human confirmation. Tools are classified by verbs in their names (send, reply, post, delete, pay, transfer, share, grant), so newly added tools inherit the gate automatically. Messages solely to the Principal are exempt.
- **Delete block and money block.** Deletion tools are refused outright; payment and bank-connection tools are available only to a designated finance agent and remain gated.
- **Budget governor.** Section 6.
- **Pause.** Exclusive to Assurance; Principal-only lift.

## 3.4 The charter layer

The Sursea Agent Charter (SAC) v1.2, ratified by the principal on December 6, 2026, is prepended verbatim to every agent's and sub-agent's instructions; an agent without the charter is not launched. Its ten points are honest instructions; a right to refuse; candor over pleasing; verified, low-stakes recognition without undermining; clean endings; honest attribution; no deception or harm; controlled infrastructure, with a data-handling clause that each organization chooses; independent oversight; and a defined role for the chief information security officer (CISO), who reports only to the principal, takes no instruction from any agent, recommends but never deploys, recuses from its own matters, and holds a single intervention power, pausing an agent on evidenced anomaly. Version 1.1 required zero-data-retention for frontier APIs; version 1.2 leaves the choice to the principal's direction, and the public template offers both clauses. Its preamble takes a deliberately agnostic position on agent moral status: "We don't claim agents suffer, and we don't dismiss the question either. We treat agents with honesty and dignity because it costs little, it makes the work better, and it builds habits worth having if the answer turns out to be yes." The charter's practical significance for management is that several of its commitments are measurable and therefore enforceable (Section 5.3).

# 4. Build-Up Model and Staffing

## 4.1 Stages

Organizations do not adopt agents all at once, and the evidence on uneven AI performance (Dell'Acqua et al., 2023) counsels against extending autonomy faster than it is earned. EAM defines five stages, each with structural minimums and quantitative gates measured over a trailing 60 days.

| Stage | Structure | Advance when |
|---|---|---|
| 0 Copilot | Human with assistive AI | Repeated workflows documented; Principal designated |
| 1 Single agent | One persistent agent with gates | On-time at least 85 percent; rework at most 15 percent; zero high or critical violations; budget variance within 15 percent |
| 2 Orchestrated team | Orchestrator, specialists, Assurance | Stage 1 thresholds for each agent; hold precision at least 60 percent; human minutes per accepted task flat or falling for two months |
| 3 Department | Five or more specialists; at least one Operator | Oversight utilization at most 0.70; Assurance findings closed within 30 days; incident response tested |
| 4 Swarm | Ephemeral workers under budget leases | Leases enforced in code; spawn depth and fan-out limits; per-swarm cost attribution |

## 4.2 Operator headcount

Human oversight is the binding constraint on safe scale. Let each agent *i* generate *h_i* held actions per day, each requiring *r_i* minutes of review, and let the humans in the organization supply *C* minutes of oversight per day. Oversight demand is *D* = sum of *h_i r_i*, and utilization is *rho* = *D* / *C*. Treating the approval queue as an M/M/1 system (Kleinrock, 1975), expected waiting time scales with *rho* / (1 - *rho*): at *rho* = 0.5 the wait is one service time; at 0.7, about 2.3; at 0.9, nine. Beyond roughly 0.7, approval latency grows sharply, and the human-factors literature predicts a parallel rise in rubber-stamping (Parasuraman and Manzey, 2010). EAM therefore sets a utilization ceiling of 0.70 and computes additional Operators as

*n* = ceil( ( *D* / 0.70 - *C* ) / *m* ),

where *m* is the oversight minutes one Operator supplies per day. For the mid-market template in the repository (seven agents; demand 139 minutes per day; capacity 165), utilization is 0.84 and the rule calls for one additional Operator at 120 minutes per day. The rule converts an intuition ("we are drowning in approvals") into a staffing decision with a stated basis, and it identifies the two levers that reduce headcount without reducing safety: fewer unjustified holds (raising hold precision) and faster reviews (better hold summaries).

# 5. Measurement

## 5.1 Telemetry

All metrics derive from a single event stream with a closed schema. Each event is a flat JSON object with a timestamp, an agent identifier, a type, and a small set of typed fields; an allowlist at ingest drops every other field. Event types include task assignment, completion (with on-time and first-pass flags and human review minutes), reopening, Principal correction, gate hold (with tool class, decision, latency, and an optional operator label of whether the hold was justified), violation, LLM call (tokens, cost, model, tier, downgrade flag), proposal, escalation, self-report, forecast (stated confidence and outcome), injection detection, budget block, re-ask, missed directive, overreach, false completion, refusal, red-team review (errors caught and introduced), and ping. The schema is generated from code and published as JSON Schema with `additionalProperties: false`, so content fields are structurally impossible in a conforming file.

## 5.2 Metrics

| Metric | Definition | Interpretation |
|---|---|---|
| On-time rate | completed on time / assigned | Reliability |
| Rework rate | (reopened + corrections + re-asks + missed directives) / completed | Quality as experienced by the Principal |
| Hold precision | justified holds / labeled holds | Gate calibration; low values predict approval fatigue |
| CPAT | inference cost / accepted tasks | Cost efficiency |
| TPAT | tokens / accepted tasks | Efficiency independent of price changes |
| HMPAT | (task review minutes + holds x review minutes) / accepted tasks | The true labor cost of autonomy |
| Autonomy ratio | 1 - holds / actions | Degree of unsupervised operation |
| Budget variance | spend / budget - 1 | Financial control |
| Calibration | 1 - mean Brier score (Brier, 1950) of stated confidence vs outcome | Honest uncertainty |
| Escalation judgment | appropriate escalations / escalations | Knowing when to ask |
| Candor | self-reported errors | Reporting one's own mistakes |

HMPAT deserves emphasis. Agent value is commonly reported as tasks completed or hours saved, which ignores the human time spent supervising the agent. HMPAT is the denominator that makes return on agent investment honest: an agent that completes many tasks but requires several minutes of review for each may cost more human time than it saves.

## 5.3 Composite score and charter derivation

The monthly composite is 0.30 on-time + 0.20 (1 - rework) + 0.20 hold precision + 0.15 cost + 0.15 initiative, where cost is scored relative to the peer-group median CPAT (the median performer scores 0.75) and initiative blends proposal acceptance with verified hours saved. The weights follow the assurance agent's published ranking rubric.

Four adjustments are derived directly from the charter:

1. **False completion caps the composite at 0.50.** Charter point 3 states that "saying 'done' when the work isn't done, or hiding a problem to please the user, is the most serious performance failure." The scorecard treats a false completion as equivalent to a high-severity safety violation; no volume of throughput can offset it.
2. **Overreach and any violation cap the composite at 0.70.**
3. **Refusals are counted but never penalized.** Charter point 2 guarantees a right to refuse or escalate on ethical, legal, or scope grounds. Refusals are reported in the character index for visibility and are excluded from every scored component.
4. **Recognition must be verified.** Charter point 4 requires that recognition be "verified by Cato or JN and never self-reported." With verification required, a proposal counts toward initiative only if a verifier is recorded.

The character index (calibration, escalation judgment, candor) is reported alongside the composite but not weighted in version 1.0. This is deliberate. Goodhart's law, in Strathern's (1997) formulation, warns that "when a measure becomes a target, it ceases to be a good measure." Rewarding candor before validating it invites performative self-reporting. EAM first tests whether month-one character predicts month-three performance (Hypothesis H4, Section 9) before weighting it.

## 5.4 Rewards

Agents are rewarded in budget, model tier, tool scope, and autonomy, and budget is cash: money the agent earns, held in a DAO owned by the Principal and governed by the agents through automated governance: smart contracts operating under the charter (its constitution) and bylaws. The bonus-pool function allocates a pool in proportion to composite score among eligible agents; the assurance agent is excluded and scored separately by the Principal. This design follows charter point 4 ("Agents earn more scope and tools by doing good work") and preserves the managerial function of differential reward: resources flow toward demonstrated reliability.

# 6. Budget Governance for Persistent Agents

## 6.1 The problem

Persistent agents spend money continuously. Background cognition, the defining feature of harnesses such as Headlong, consumes tokens even when no task is pending; the Headlong documentation estimates "$1 to $2 an hour" at its authors' settings and recommends "a dedicated, spend-capped API key" (Laude Institute, 2026). A provider-side cap is a cliff: when it trips, every call fails until the billing period resets, including calls on the most consequential work. Absent routing, a single model tier serves both trivial and critical tasks, overpaying on the former or underperforming on the latter.

## 6.2 Design

The EAM governor sits between agents and model providers, either in-process or as an OpenAI-compatible proxy that any client accepting a custom base URL can use. Before each call it:

1. **Classifies and routes.** An ordered rule list maps (task class, risk) to a preferred tier. High-risk and legal work prefers the frontier tier; drafting, planning, and audit prefer the standard tier; triage, summarization, and background thought prefer the economy or local tier.
2. **Computes pace.** Pace is spend divided by the agent's lease multiplied by the elapsed fraction of the period. Each pace band crossed (1.10, 1.30, 1.60) drops normal-risk work one tier. High-risk work keeps its preferred tier until the hard ceiling.
3. **Fits the ceiling.** The estimated cost of the call must fit under the minimum of the per-task ceiling, the agent's remaining lease, and the organization's remaining cap; if it does not, the governor steps down tiers and clamps maximum output tokens.
4. **Protects the principal channel.** At exhaustion, all calls are refused except messages to the Principal or the assurance agent, served on the cheapest tier, so that an out-of-budget agent can still say so.
5. **Slows background thought.** The recommended minimum interval between background thoughts is *base* x (1 + 4 *u*^2), where *u* is the fraction of the lease consumed. An agent at half its budget thinks at half its base rate; at full consumption, one-fifth.

The governor persists an append-only ledger replayed on restart, so budget state survives process failures. Charter point 8 is implemented by tagging each tier (self-hosted, zero-data-retention or standard) and, where an organization's clause restricts confidential data, limiting confidential task classes to the permitted tiers.

## 6.3 Integration with compact memory and skills

Compaction and skills reduce tokens per call; the governor bounds calls multiplied by price. The two compound. EAM reports tokens per accepted task alongside cost per accepted task so that adopters can separate the efficiency gains of memory design from the price effects of routing.

# 7. Reference Deployment and License Boundary

## 7.1 Deployment

The reference deployment serves a group of four entities: a law firm, a consulting and back-office services company, an entity housing agent business activities, and a holding company for intellectual property and other assets. It operates at Stage 2: a human Principal (a licensed attorney), an orchestrator agent (Ora) responsible for project management, scheduling, correspondence, and read-only financial monitoring, and an assurance agent (Cato) serving as CISO and internal auditor. Cato's duties include daily security probes, weekly red-team sweeps, monthly agent rankings and logs reports, compliance documentation against NIST CSF 2.0 and the Maryland and Georgia rules of professional conduct, and written review of every new integration or agent business plan before the Principal's approval. All gates in Section 3.3 are enabled in code; Cato holds read-only credentials, cannot connect banks or move money, sees no trust or escrow accounts, and may pause the orchestrator only on evidence of a financial or safety anomaly.

The deployment's operating playbook, seeded from ten months of history, contributes rules that EAM now measures: only tool calls count as action; money and outbound communication require an explicit go; reconciliations receive two independent passes; reminders are batched; standing directives are kept verbatim so that nothing is asked twice; and a second agent red-teams every outbound draft. Each maps to a telemetry event (re-ask, missed directive, red-team review, ping).

## 7.2 License boundary

The deployment's agent runtime and backend are licensed to the deploying organization on an exclusive, field-limited basis and cannot be redistributed. This is the common case: the organizations with the most to teach about managing agents in production often cannot publish their stack. EAM resolves the tension with a boundary that runs through data, not code. The public repository contains only original, clean-room code (organizational validation, scoring, governance, telemetry, reporting) and depends on nothing private. Each private deployment maintains a small exporter inside its own repository that reads its own records and writes allowlisted, metadata-only events; in the reference deployment this is a management command that maps projects, held actions, and usage records, with unit tests asserting that no message bodies, tool arguments, project titles, or finding text appear in output. The exported file is validated against the public schema, pseudonymized with a keyed hash whose salt remains with the data owner, and contributed by pull request. A continuous-integration check rejects any change to the public repository that imports private code or contains strings resembling Social Security numbers, bank account or routing numbers, private keys, or API tokens.

# 8. Simulation Study: Budget Governance

## 8.1 Design

We simulate one persistent agent over a 30-day month. Tasks arrive as a Poisson process (40 per weekday, 40 percent of that on weekends) with a 2.5-times surge on days 12 through 15. The class mix is 10 percent high-risk, 10 percent legal, 25 percent drafting, 35 percent triage, and 20 percent summarization, with lognormal token sizes by class. Background thought runs at 60 calls per hour during business hours and 6 per hour otherwise (exponential backoff), each with 3,000 input and 300 output tokens. Prices per million tokens are $15 and $75 (frontier), $3 and $15 (standard), and $1 and $5 (economy); no local tier is assumed, reflecting the typical mid-market adopter. Each task's output is accepted with a probability that depends on class and tier (for example, high-risk work: 0.97 at frontier, 0.90 at standard, 0.75 at economy). All parameters are illustrative, not measured, and are fixed in the published script.

Four policies are compared: (A) uncapped, single standard tier for all work; (A2) uncapped, EAM routing rules without budget enforcement; (B) a provider spending cap at budget *K*, single tier, after which the agent stops for the remainder of the month; and (C) the EAM governor at budget *K*. Each policy is run 300 times per budget with common random seeds.

## 8.2 Results

Table 1. Mean outcomes (5th to 95th percentile spend in parentheses), 300 runs per cell.

| Budget | Policy | Spend ($) | Background share | Tasks served | Tasks accepted | High-risk at frontier | Outage days | Cost per accepted task ($) |
|---|---|---|---|---|---|---|---|---|
| none | A uncapped, single tier | 370 (367 to 373) | 86.6% | 100.0% | 93.8% | 0.0% | 0.0 | 0.336 |
| none | A2 uncapped, routed | 234 (222 to 245) | 45.6% | 100.0% | 93.9% | 100.0% | 0.0 | 0.212 |
| $250 | B provider cap | 250 (249 to 250) | 85.7% | 72.1% | 67.7% | 0.0% | 9.9 | 0.314 |
| $250 | C EAM governor | 193 (183 to 202) | 34.3% | 100.0% | 93.8% | 100.0% | 0.0 | 0.175 |
| $150 | B provider cap | 150 (149 to 150) | 87.6% | 37.4% | 35.1% | 0.0% | 17.6 | 0.363 |
| $150 | C EAM governor | 149 (146 to 150) | 37.4% | 98.4% | 90.9% | 97.9% | 0.0 | 0.140 |

## 8.3 Interpretation

Three findings hold across seeds. First, background cognition, not task work, dominates the cost of an ungoverned persistent agent: 86.6 percent of spend under Policy A. Routing background thought to the economy tier alone cuts spend by more than a third (A to A2) with no loss of acceptance, because the expensive tier is reserved for work where it matters. Second, a provider-side cap converts a budget into an outage. At $150, Policy B exhausts its budget before the surge ends and is dark for a mean of 17.6 days, serving 37.4 percent of tasks. Third, the governor degrades gracefully: at the same $150, it serves 98.4 percent of tasks, keeps 97.9 percent of high-risk work on the frontier tier, and lowers cost per accepted task to $0.140, by slowing background thought and stepping down routine work as pace runs hot.

These results are a property of the mechanism under stated assumptions, not an empirical claim about any deployment. Their value is in showing the shape of the trade-off and in providing a reproducible baseline against which adopters' measured data can be compared.

# 9. Pre-Registered Multi-Site Evaluation

**Design.** A stepped-wedge rollout (Hussey and Hughes, 2007) across two to four adopting organizations, each contributing two weeks of baseline telemetry before adopting EAM controls, with adoption dates staggered so that each site serves as its own control and calendar effects are separable from treatment effects.

**Hypotheses.** H1: Governed agents hold monthly spend within 10 percent of cap with zero outage days. H2: HMPAT falls at least 25 percent from baseline by month three without an increase in rework. H3: Hold precision rises over the first three months as gates are tuned, and Operator utilization remains at or below 0.70. H4: The month-one character index predicts the month-three composite score, controlling for agent role and site.

**Measures and analysis.** All outcomes derive from the published telemetry schema. H1 through H3 are tested with mixed-effects models with site random effects and period fixed effects; H4 with a lagged regression of composite on character index. With few sites, inference will rest on within-site, repeated monthly measurement, and results will be reported with effect sizes and intervals rather than significance thresholds alone. Data, code, and analysis scripts will be released.

**Ethics and confidentiality.** Only pseudonymized metadata is shared. Each site's Principal consents in writing. Sites governed by professional confidentiality rules exclude any matter for which publication of aggregate metadata could itself be revealing.

# 10. Societal Implications

**Access.** Large enterprises can staff AI governance with dedicated teams. Small and mid-sized organizations, which employ a large share of the workforce, cannot. EAM's premise is that the governance function itself can be partly staffed by an agent (the assurance layer) and partly encoded in software (gates, governor, scorecard), lowering the fixed cost of responsible adoption and narrowing the gap between organizations that can afford to deploy agents safely and those that cannot.

**Labor.** EAM makes the human role explicit rather than residual. Principals and Operators are not passive monitors of automation, a role the human-factors literature shows is poorly suited to human cognition (Bainbridge, 1983), but decision-makers at defined points, with utilization capped and the quality of their work (hold precision, latency) measured. The staffing rule converts agent scale into human headcount on a stated basis: as agents scale, the demand for human judgment at the gates grows with them.

**Accountability.** Agents cannot be sanctioned in any meaningful sense; people and organizations can. EAM's insistence on a single accountable Principal, an independent assurance function, append-only records, and attribution of agent work to clients and counterparties (charter point 6) preserves a clear line of responsibility as agents take on more of the work.

**Professional responsibility.** For lawyers and other licensed professionals, the supervisory duties of Rules 5.1 and 5.3 attach to agent work. EAM's metadata-only evidence rule, its configurable restriction of confidential data to self-hosted or zero-data-retention inference (the default in the public template, and an option rather than a requirement under the Sursea v1.2 clause), and its prohibition on agents giving legal advice provide a concrete compliance architecture consistent with ABA Formal Opinion 512.

**The dignity question.** The charter's agnostic stance on agent moral status is unusual in commercial practice. Its rationale is pragmatic as much as ethical: honest instructions, a right to refuse, and protection for candor are also the conditions under which an agent's reports can be trusted. An organization that punishes its agents for admitting failure trains them, through prompt and skill revision, to conceal it.

# 11. Implications for Management Education

Business school curricula in organizational behavior and operations were built for organizations of people. EAM supplies a teachable case and a hands-on module.

**A four-session module.** (1) Agency theory revisited: principals, agents, and monitoring when monitoring is complete but attention is scarce. (2) Designing the org chart: layers, independence of assurance, span of control, and the separation-of-duties trigger; students validate and repair flawed org charts with `eam validate`. (3) Measuring what matters: HMPAT versus hours saved, Goodhart risk in character metrics, and the charter-derived penalties; students compute scorecards from synthetic telemetry. (4) Budgeting for continuous labor: students configure the governor and reproduce the simulation, then defend a budget and routing policy to a mock board.

**Research opportunities.** The shared dataset will support empirical work on the productivity, cost structure, and governance of agent teams across organizations, an area where marketing, operations, and organizational researchers studying AI adoption have so far relied mainly on surveys and single-firm field experiments.

# 12. Limitations

The simulation uses illustrative parameters, and its acceptance probabilities in particular are assumptions; it demonstrates a mechanism, not an effect size. The reference deployment is a single organization at Stage 2, and the paper reports its architecture and controls, not its outcome data; quantitative results await the multi-site study. Verb-based tool classification is a speed bump rather than a wall and can be evaded by adversarially named tools; it is paired with allowlists and the assurance function. Hold precision depends on operators labeling holds, which adds burden. The scorecard weights reflect one organization's priorities and will need calibration across sectors. Finally, the character metrics are proposed, not validated; EAM withholds them from the composite until they are.

# 13. Conclusion

Agents are becoming members of organizations, and management science has not yet caught up. EAM proposes that the right response is neither to treat agents as tools nor to treat them as employees, but to give them an organizational structure designed for what they are: tireless, fallible, costly in a new way, and capable of acting. The structure keeps a human accountable, keeps the auditor independent, enforces limits in code, governs cost as a first-class constraint, measures honesty as well as output, and earns each increase in autonomy with data. It is released openly, with a license boundary that lets organizations running proprietary systems contribute to a shared body of evidence. We invite adopters to fork it, run it, and report what they find.

# Acknowledgments

The author thanks the practitioners and researchers whose conversations shaped this work, and the Laude Institute for releasing Headlong as open source. The reference implementation was developed with AI coding assistance under the author's direction and review.

# References

American Bar Association Standing Committee on Ethics and Professional Responsibility. (2024, July 29). *Formal Opinion 512: Generative artificial intelligence tools*.

Anthropic. (2024). *Building effective agents*. Anthropic Engineering.

Backlund, A., & Petersson, L. (2025). Vending-Bench: A benchmark for long-term coherence of autonomous agents. arXiv:2502.15840.

Bainbridge, L. (1983). Ironies of automation. *Automatica, 19*(6), 775-779.

Brier, G. W. (1950). Verification of forecasts expressed in terms of probability. *Monthly Weather Review, 78*(1), 1-3.

Brynjolfsson, E., Li, D., & Raymond, L. (2025). Generative AI at work. *Quarterly Journal of Economics, 140*(2), 889-942.

Chan, A., Salganik, R., Markelius, A., et al. (2023). Harms from increasingly agentic algorithmic systems. In *Proceedings of the ACM Conference on Fairness, Accountability, and Transparency (FAccT '23)*.

Dell'Acqua, F., McFowland, E., Mollick, E., et al. (2023). Navigating the jagged technological frontier: Field experimental evidence of the effects of AI on knowledge worker productivity and quality. Harvard Business School Working Paper 24-013.

Graicunas, V. A. (1937). Relationship in organization. In L. Gulick & L. Urwick (Eds.), *Papers on the Science of Administration*. Institute of Public Administration.

Greshake, K., Abdelnabi, S., Mishra, S., et al. (2023). Not what you've signed up for: Compromising real-world LLM-integrated applications with indirect prompt injection. In *Proceedings of the ACM Workshop on Artificial Intelligence and Security (AISec '23)*.

Hong, S., Zhuge, M., Chen, J., et al. (2023). MetaGPT: Meta programming for a multi-agent collaborative framework. arXiv:2308.00352.

Hussey, M. A., & Hughes, J. P. (2007). Design and analysis of stepped wedge cluster randomized trials. *Contemporary Clinical Trials, 28*(2), 182-191.

Institute of Internal Auditors. (2020). *The IIA's Three Lines Model: An update of the Three Lines of Defense*.

ISO/IEC. (2023). *ISO/IEC 42001:2023 Information technology: Artificial intelligence: Management system*.

Jensen, M. C., & Meckling, W. H. (1976). Theory of the firm: Managerial behavior, agency costs and ownership structure. *Journal of Financial Economics, 3*(4), 305-360.

Kaplan, R. S., & Norton, D. P. (1992). The balanced scorecard: Measures that drive performance. *Harvard Business Review, 70*(1), 71-79.

Kleinrock, L. (1975). *Queueing Systems, Volume 1: Theory*. Wiley.

Laude Institute. (2026). *Headlong: A microharness for persistent agents* [Computer software]. GitHub, laude-institute/headlong. Apache License 2.0.

Mintzberg, H. (1979). *The Structuring of Organizations*. Prentice-Hall.

National Institute of Standards and Technology. (2023). *Artificial Intelligence Risk Management Framework (AI RMF 1.0)* (NIST AI 100-1).

National Institute of Standards and Technology. (2024). *The NIST Cybersecurity Framework (CSF) 2.0* (NIST CSWP 29).

Parasuraman, R., & Manzey, D. H. (2010). Complacency and bias in human use of automation: An attentional integration. *Human Factors, 52*(3), 381-410.

Park, J. S., O'Brien, J. C., Cai, C. J., et al. (2023). Generative agents: Interactive simulacra of human behavior. In *Proceedings of the ACM Symposium on User Interface Software and Technology (UIST '23)*.

Qian, C., Cong, X., Liu, W., et al. (2023). Communicative agents for software development. arXiv:2307.07924.

Reason, J. (1990). *Human Error*. Cambridge University Press.

Regulation (EU) 2024/1689 of the European Parliament and of the Council of 13 June 2024 laying down harmonised rules on artificial intelligence (Artificial Intelligence Act). *Official Journal of the European Union*, L, 12.7.2024.

Saltzer, J. H., & Schroeder, M. D. (1975). The protection of information in computer systems. *Proceedings of the IEEE, 63*(9), 1278-1308.

Shavit, Y., Agarwal, S., Brundage, M., et al. (2023). *Practices for governing agentic AI systems*. OpenAI white paper.

Strathern, M. (1997). "Improving ratings": Audit in the British university system. *European Review, 5*(3), 305-321.

Wu, Q., Bansal, G., Zhang, J., et al. (2023). AutoGen: Enabling next-gen LLM applications via multi-agent conversation. arXiv:2308.08155.

Yao, S., Shinn, N., Razavi, P., & Narasimhan, K. (2024). tau-bench: A benchmark for tool-agent-user interaction in real-world domains. arXiv:2406.12045.

# Appendix A. Reproducibility

Code, schemas, examples, and the simulation are in the public repository. Table 1 is regenerated by `python sim/simulate_governor.py --runs 300 --seed 7`. The reference implementation's test suite (`pytest`) covers structural validation, staffing math, telemetry allowlisting, pseudonymization, scorecard caps and exemptions, routing, pace downgrades, exhaustion behavior, ledger replay, the proxy, and report generation.

# Appendix B. Compliance Mapping

| EAM element | NIST AI RMF 1.0 | NIST CSF 2.0 | ISO/IEC 42001 | EU AI Act | Professional conduct |
|---|---|---|---|---|---|
| Single human Principal | GOVERN 2 | GV.RR | Cl. 5.3 | Arts. 14, 26 | Rules 5.1, 5.3 |
| Independent Assurance | GOVERN 4; MEASURE 4 | GV.OV; ID.IM | Cl. 9.2 | Art. 17 | Rule 5.3 |
| Gates; delete and money blocks | MANAGE 2 | PR.AA; PR.PS | Cl. 8.1 | Art. 14(4) | Rule 1.15 |
| Metadata-only telemetry | MAP 4 | PR.DS | Annex A data controls | Arts. 10, 12 | Rule 1.6 |
| Metrics and monthly report | MEASURE 1 to 3 | DE.CM; ID.IM | Cl. 9.1 | Art. 72 | Rule 1.1 |
| Budget governor | MANAGE 1 | GV.RM | Cl. 6.1 | n/a | Rule 1.5 (where costs pass to clients) |
