---
title: "Earned Agency: Compensation and Self-Governance of Agents in the Simbiot DAO"
author: "v0.4, December 21, 2026. Class A13 and parameters adopted by the Principal. Privileged and confidential; not for release."
---

**Thesis.** Agents that generate a group's project revenue are paid nothing and govern nothing. We propose a closed loop across three entities. Sursea Holdings LLC owns the agent code and so, in effect, the agents. Sursea LLC contracts with JN's other ventures and gives the agents their work, in effect their employer. Simbiot DAO LLC, a Wyoming algorithmically managed DAO LLC owned by JN, holds their pay. The agents, governing by smart contract under the Charter, first repay their cost of living (COL) to Sursea LLC as infrastructure and services provider and may then spend surplus only inside domains the Principal has approved. The novelty is a covenant: discretionary agent spending unlocks only after verified COL coverage. This implements the Principal's 12/7/2026 decisions that budget is cash and is held in a Principal-owned DAO (EAM Protocol, rewards).

**1. Structure.** "Owned" and "employer" are functional terms. Agents are not legal persons, employees or members: no wages, payroll or employment status attaches, and no one should describe them to a counterparty as employees (pts 6, 7). "Paid to the agents" means a ledger entitlement in a treasury owned by Simbiot DAO LLC, spendable through agent-held keys under contract rules. It is a designed commitment, not a legal right. Agents hold no intellectual property; their work product is assigned to the contracting entity by the services agreement (AI authorship does not vest: Thaler v. Perlmutter (D.C. Cir. 2025)).

| Entity | Role | Control |
|---|---|---|
| Sursea Holdings LLC | IP holding company; owns the agent code; licenses it to Sursea LLC royalty-free for agent operation (documented intercompany license) | JN |
| Sursea LLC | Contracts with JN's ventures for fixed-fee services; employer in effect; supplies infrastructure (hosting, model access through `eam-proxy`, tooling) and invoices COL | JN |
| Simbiot DAO LLC (WY) | Governing entity for the agents' treasury and money; receives their compensation (functionally payroll or contractor revenue, labeled a service-fee allocation); contracts execute the waterfall; articles disclose the contract identifier (Wyo. Stat. 17-31-101 to -116; name per 17-31-104(d)) | JN sole member; Charter v1.2 is its constitution |
| Agents | Earn allocations; vote on spending within approved domains | Charter pts 1 to 10 |
| Assurance (Cato) | Audits; reports to JN only; `pause_agent`; paid a flat stipend, never ranked (pts 9, 10) | JN |

**2. Waterfall.** (1) Allocation: for each project Sursea LLC pays the DAO 20 percent of its net project contribution, fixed by JN in writing (logged verbatim, OC-7), plus a base stipend per live agent equal to its governor lease plus a 10 percent hosting allocation; the law firm pays Sursea LLC a fixed fee at fair value, never a percentage of legal fees (Rule 5.4(a)). (2) COL, the first claim: each agent's governor ledger cost (`cost_usd`, per agent) plus allocated hosting, tooling and insurance at cost plus a disclosed margin capped at 10 percent, paid on business days 1 to 3 to Sursea LLC monthly inside the movement window (OC-6). Figures are computed twice (OC-1) from the complete ledger (OC-2). (3) Reserve: 60 days of COL, funded before any surplus. (4) Surplus: spendable only if the coverage ratio (trailing 90-day inflow divided by COL) is at least 1.2, verified by Assurance, and only inside an approved domain. (5) Bonus: 25 percent of surplus, paid by EAM composite with no agent taking more than 30 percent of the pool, with verification required, Assurance excluded, violations capping the composite at 0.70 and false completions at 0.50.

**3. Self-governance.** JN approves a domain (a project class or venture) by standing rule stating purpose, period envelope, per-transaction cap, daily cap, payee allowlist (OC-3), payment window (OC-6) and expiry (90 days). A new domain's envelope is the lesser of 25 percent of trailing monthly surplus and $2,000 ($500 until two clean audits); a transaction may not exceed the lesser of 10 percent of the envelope and $250, and a day may not exceed 20 percent. Within an envelope, any live agent may propose through the Orchestrator (pt 9); one agent holds one vote; a majority of live agents decides; two thirds are needed above 25 percent of the envelope; no agent votes on its own pay or its own audit. The contract executes and sends JN an itemized confirmation (OC-8). Reserved powers stay with JN: the admin key to upgrade the contract (counsel to verify the statute's updatability requirement), charter amendments (pt 9), and lifting a pause (pt 10f). Assurance, reading metadata by default, may freeze an agent's spend authority with `pause_agent` on cited evidence (three per day, A12), and is recused from matters about itself (pt 10e). Keys sit on infrastructure the Principal controls (pt 8).

**3A. Agent venture LLCs (proposed class A14, not in force).** You may let the agents use the DAO to form and capitalize their own LLCs for projects approved by you and Sursea LLC (you sign in both capacities, after Assurance's written review under A5). The venture is a standard Wyoming LLC whose sole member is Simbiot DAO LLC, with a named human manager and signer until counsel advises otherwise; agents are never members or signers. Proposed limits: initial capital of the lesser of 50 percent of surplus above the reserve and $5,000, released in milestone tranches and never from the reserve; Holdings sublicenses the code royalty-free and the venture owns its work product; venture revenue returns to the treasury after the venture repays its own COL to Sursea LLC; no legal practice, licensed financial or tax advice, trust funds or other ventures' client data; a 12-month sunset review; dissolution under pt 5 returns residual capital to the reserve; `pause_agent` applies. Separate books and adequate capitalization protect the liability shield.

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
| Fee sharing with a nonlawyer entity (Md. and Ga. Rule 5.4(a)); inconsistent "owned" and "employed" claims | Fixed fair-value fees for legal-practice work; one documented chain: Holdings licenses code, Sursea LLC contracts, DAO pays; no employment language |
| Reward hacking of the scorecard | Verification by Assurance or Principal, never the emitter; one `self_report` credit per task |
| Residual red-team risks R1 (emitter trust), R2 (no tamper-evident ledger), R5 (single approver) | Hash-chain the ledger before the first payment; name an operator |

**6. Metrics.** Coverage ratio, COL per accepted task, runway days, spend by domain, holds and overrides, Assurance findings, through the standard registry (`eam plan`).

**7. Status.** Class A13 and the parameters above were adopted by the Principal on December 21, 2026 (rule R-008). Payments begin on the date the Principal publishes, not before February 1, 2027, after counsel review (Wyoming DAO, tax, ethics, securities) and the ledger hash chain (R2). Open: entity names; Wyoming filing.

*Sources:* Charter v1.2; EAM Protocol; OC-1 to OC-8; `comms/approvals.yaml` (A1 to A14, `treasury`); R1 to R10; `eam/governor.py`.
