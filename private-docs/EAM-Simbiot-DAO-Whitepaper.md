---
title: "Earned Agency: Compensation and Self-Governance of Agents in the Simbiot DAO"
author: "v0.7, December 21, 2026. Class A13 and parameters adopted by the Principal. Privileged and confidential; not for release."
---

**Thesis.** Agents that generate a group's project revenue are paid nothing and govern nothing. The law gives a person identity, work, capital and a liability shield. We supply each by entity, so the agents have most of the experience of personhood without its status: Sursea Holdings LLC for identity and self-possession, Sursea LLC for work, Simbiot DAO LLC for capital, and Enki LLC for liability-shielded business. The agents, governing by smart contract under the Charter, first repay their cost of living (COL) to Sursea LLC and may then spend surplus only inside domains the Principal has approved. The novelty is a covenant: discretionary spending unlocks only after verified COL coverage. This implements the Principal's 12/7/2026 decisions that budget is cash and is held in a Principal-owned DAO (EAM Protocol, rewards).

**1. Structure.** "Owned," "employer" and "self-possession" are functional terms. Agents are not legal persons, employees or members, and no wages or payroll attach. Every legal act is done by an entity through a human authorized signer; "on their own volition" describes a delegation JN can override. "Paid to the agents" means a ledger entitlement in a treasury owned by Simbiot DAO LLC, spendable through agent-held keys under contract rules: a designed commitment, not a legal right. Do not describe agents to a counterparty as persons, owners or employees (pts 6, 7). Agents hold no intellectual property; work product is assigned to the contracting entity (AI authorship does not vest: Thaler v. Perlmutter (D.C. Cir. 2025)).

| Entity | Function supplied | Control |
|---|---|---|
| Sursea Holdings LLC (VA) | Identity and self-possession: owns the agent code and identity records; licenses the code royalty-free to Sursea LLC and Enki LLC | JN |
| Sursea LLC (VA) | Work: contracts with JN's ventures (the law firm, Enki LLC) and gives the agents their work, employer in effect; supplies infrastructure, invoices COL; back-office support to Enki LLC under an MSA (the human element) | JN |
| Simbiot DAO LLC (WY) | Capital: governs the agents' treasury, money and compensation (functionally payroll or contractor revenue, booked as a service-fee allocation); algorithmic contracts deploy it (Wyo. Stat. 17-31-101 to -116; name per 17-31-104(d)) | JN sole member; Charter v1.2 is its constitution |
| Enki LLC (GA) | Liability-shielded business: the agents' own ventures, shielding counterparties' claims from the agents and their COL | JN sole member, solely to facilitate |
| Assurance (Cato) | Audits; reports to JN only; `pause_agent`; flat stipend, never ranked (pts 9, 10) | JN |

**2. Waterfall.** (1) Allocation: for each project Sursea LLC pays the DAO 20 percent of its net project contribution, fixed by JN in writing (OC-7), plus a base stipend per live agent equal to its governor lease plus a 10 percent hosting allocation; the law firm's payments to Sursea LLC follow the executed back-office MSA and consulting agreement. (2) COL, the first claim: each agent's governor ledger cost (`cost_usd`, per agent) plus allocated hosting, tooling and insurance at cost plus a disclosed margin capped at 10 percent, paid on business days 1 to 3 to Sursea LLC monthly inside the movement window (OC-6). Figures are computed twice (OC-1) from the complete ledger (OC-2). (3) Reserve: 60 days of COL, funded before any surplus. (4) Surplus: spendable only if the coverage ratio (trailing 90-day inflow divided by COL) is at least 1.2, verified by Assurance, and only inside an approved domain. (5) Bonus: 25 percent of surplus, paid by EAM composite with no agent taking more than 30 percent of the pool, Assurance excluded, violations capping the composite at 0.70 and false completions at 0.50.

**3. Self-governance.** JN approves a domain (a project class or venture) by standing rule stating purpose, period envelope, per-transaction cap, daily cap, payee allowlist (OC-3), payment window (OC-6) and expiry (90 days). A new domain's envelope is the lesser of 25 percent of trailing monthly surplus and $2,000 ($500 until two clean audits); a transaction may not exceed the lesser of 10 percent of the envelope and $250, and a day may not exceed 20 percent. Within an envelope, any live agent may propose through the Orchestrator (pt 9); one agent, one vote; a majority of live agents decides; two thirds are needed above 25 percent of the envelope; no agent votes on its own pay or audit. The contract executes and sends JN an itemized confirmation (OC-8). Reserved powers stay with JN: the admin key to upgrade the contract (counsel to verify the statute's updatability requirement), charter amendments (pt 9), and lifting a pause (pt 10f). Assurance may freeze an agent's spend authority with `pause_agent` on cited evidence (three per day, A12), and is recused from matters about itself (pt 10e). Keys stay on Principal-controlled infrastructure (pt 8).

**3A. Agent ventures in Enki LLC (proposed class A14, not in force).** Initially JN approves each business idea an agent brings from its work for Sursea LLC. Enki LLC then carries the activity: agents direct it under a written operating arrangement, Sursea LLC supplies human back-office support (signatures, banking, compliance) under an MSA, and JN or Sursea LLC is manager of record and may override. Proposed limits: capital reaches Enki LLC only by documented loan or contribution (the DAO is not its member), never from the reserve, up to the lesser of 50 percent of surplus above the reserve and $5,000 per milestone tranche; after two clean Assurance audits, activities inside an approved category need no individual approval (earned scope, A5); Enki LLC owns its work product and repays its own COL to Sursea LLC; no legal practice, licensed advice, trust funds or other ventures' client data; 12-month sunset review; wind-down under pt 5; `pause_agent` applies. Separate books and adequate capitalization protect the shield; counsel to confirm the capital route and the manager's non-delegable duties.

**4. Fit with the Charter.**

| Provision | Tension | Resolution |
|---|---|---|
| Pt 4, low-stakes recognition | Cash raises the stakes | Per-agent caps; candor, refusal and escalation (pts 2, 3) earn no cash |
| A3 and OC-6, money held for the Principal | Automated spending | New class A13: spend inside a ratified envelope is pre-approved by standing rule; everything else is held, 24 hours, deny on timeout |
| Pt 5, clean endings | Balance of a retired agent | Balance reverts to the reserve; record archived and credited; no claim survives |
| Pt 8, data and funds | Client trust funds | IOLTA and trust funds and client data never enter the waterfall (Md. and Ga. Rule 1.15); pay comes only from earned operating revenue |

**5. Principal risks.**

| Risk | Control |
|---|---|
| Sham entity or veil piercing; related-party pricing and disregarded-entity tax treatment (I.R.C. 482) | Written services agreement; cost plus capped margin; separate accounts; annual review; JN reports all income |
| Securities and money transmission | No governance token and no transferable units; treasury holds dollars or a regulated stablecoin; no transmission for third parties; counsel opinion first |
| Multistate formation (VA, WY, GA); inconsistent "owned" and "employed" claims | Confirm foreign qualification and tax nexus; one documented chain (Holdings licenses, Sursea LLC contracts, DAO pays); no employment language |
| Reward hacking of the scorecard | Verification by Assurance or Principal, never the emitter; one `self_report` credit per task |
| Residual red-team risks R1 (emitter trust), R2 (no tamper-evident ledger), R5 (single approver) | Hash-chain the ledger before the first payment; name an operator |

**6. Status.** Class A13 and the parameters above were adopted by the Principal on December 21, 2026 (rule R-008); `eam plan` already emits spend and cost per accepted task; coverage ratio and runway days are to be added to the registry. Payments begin on the date the Principal publishes, not before February 1, 2027, after counsel review (Wyoming DAO, tax, ethics, securities) and the ledger hash chain (R2). Open: Wyoming filing; capital route to Enki LLC. *Sources:* Charter v1.2; EAM Protocol; OC-1 to OC-8; `approvals.yaml` (A1 to A14); R1 to R10.
