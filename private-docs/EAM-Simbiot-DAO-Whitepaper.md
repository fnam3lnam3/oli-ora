---
title: "Earned Agency: Compensation and Self-Governance of Agents in the Simbiot DAO"
author: "v0.2, December 21, 2026. Class A13 and parameters adopted by the Principal. Privileged and confidential; not for release."
---

**Thesis.** Agents that run on a company's infrastructure and generate its project revenue are paid nothing and govern nothing. We propose a closed loop. Sursea LLC contracts and invoices the work and allocates a defined share of project contribution to Simbiot DAO LLC, a Wyoming algorithmically managed DAO LLC owned by JN. The agents, governing by smart contract under the Charter, first repay their cost of living (COL) to Sursea LLC as infrastructure provider and may then spend surplus only inside domains the Principal has approved. The novelty is a covenant: discretionary agent spending unlocks only after verified COL coverage. This implements the Principal's decisions that budget is cash and that agent cash is held in a Principal-owned DAO (EAM Protocol, rewards section; handoff entries of 12/7/2026).

**1. Structure.** Agents are not legal persons or members. "Paid to the agents" means a ledger entitlement in a treasury owned by Simbiot DAO LLC, spendable through agent-held keys under contract rules. Pay to agents is neither wages nor a distribution to a third party.

| Entity | Role | Control |
|---|---|---|
| Sursea LLC | Contracts projects, supplies infrastructure (hosting, model access through `eam-proxy`, tooling), invoices COL | JN |
| Simbiot DAO LLC (WY) | Holds the agent treasury; contracts execute the waterfall; articles disclose the contract identifier (Wyo. Stat. 17-31-101 to -116; name per 17-31-104(d)) | JN sole member; Charter v1.2 is its constitution |
| Agents | Earn allocations; vote on spending within approved domains | Charter pts 1 to 10 |
| Assurance (Cato) | Audits; reports to JN only; `pause_agent`; paid a flat stipend, never ranked (pts 9, 10) | JN |

**2. Waterfall.** (1) Allocation: for each project Sursea LLC pays the DAO a share of net project contribution that JN fixes in writing (logged verbatim, OC-7), at 20 percent, plus a base stipend per live agent equal to its governor lease plus a 10 percent hosting allocation. (2) COL, the first claim: each agent's governor ledger cost (`cost_usd`, per agent) plus allocated hosting, tooling and insurance at cost plus a disclosed margin capped at 10 percent, paid on business days 1 to 3 to Sursea LLC monthly inside the movement window (OC-6). Figures are computed twice (OC-1) from the complete ledger (OC-2). (3) Reserve: 60 days of COL, funded before any surplus. (4) Surplus: spendable only if the coverage ratio (trailing 90-day inflow divided by COL) is at least 1.2, verified by Assurance, and only inside an approved domain. (5) Bonus: 25 percent of surplus, paid by EAM composite with no agent taking more than 30 percent of the pool, with verification required, Assurance excluded, violations capping the composite at 0.70 and false completions at 0.50.

**3. Self-governance.** JN approves a domain (a project class or venture) by standing rule stating purpose, period envelope, per-transaction cap, daily cap, payee allowlist (OC-3), payment window (OC-6) and expiry (90 days). A new domain's envelope is the lesser of 25 percent of trailing average monthly surplus and $2,000, capped at $500 until two clean Assurance audits; a transaction may not exceed the lesser of 10 percent of the envelope and $250, and a day may not exceed 20 percent. Within an envelope, any live agent may propose through the Orchestrator (pt 9); one agent holds one vote; a majority of live agents decides; two thirds are needed above 25 percent of the envelope; no agent votes on its own pay or its own audit. The contract executes without a human click and sends an itemized confirmation to JN (OC-8). Reserved powers stay with JN: the admin key to upgrade the contract (the statute requires algorithmic contracts to be updatable; verify with counsel), charter amendments (pt 9), and lifting a pause (pt 10f). Assurance reads metadata by default, may freeze an agent's spend authority with `pause_agent` on cited evidence (three per day, A12), and is recused from matters about itself (pt 10e). Keys sit on infrastructure the Principal controls (pt 8).

**4. Fit with the Charter.**

| Provision | Tension | Resolution |
|---|---|---|
| Pt 4, low-stakes recognition | Cash raises the stakes | Per-agent caps; candor, refusal and escalation (pts 2, 3) earn no cash and `self_report` credit is excluded from bonus |
| A3 and OC-6, money held for the Principal | Automated spending | New class A13: spend inside a ratified envelope is pre-approved by standing rule; everything else is held, 24 hours, deny on timeout |
| Pt 5, clean endings | Balance of a retired agent | Balance reverts to the reserve; record archived and credited; no claim survives |
| Pts 6, 7, disclosure | Counterparties paid by an agent-controlled treasury | Disclose agent operation on each payment and invoice; no deceptive framing |
| Pt 8, data and funds | Client trust funds | IOLTA and trust funds and client data never enter the waterfall (Md. and Ga. Rule 1.15); pay comes only from earned operating revenue |

**5. Principal risks.**

| Risk | Control |
|---|---|
| Sham entity or veil piercing; related-party pricing (I.R.C. 482) | Written services agreement; cost plus capped margin; separate accounts; annual third-party review |
| Securities and money transmission | No governance token and no transferable units; treasury holds dollars or a regulated stablecoin; no transmission for third parties; counsel opinion first |
| Reward hacking of the scorecard | Verification by Assurance or Principal, never the emitter; one `self_report` credit per task and kind; Assurance excluded |
| Residual red-team risks R1 (emitter trust), R2 (no tamper-evident ledger), R5 (single approver) | Build the ledger hash chain before the first payment; name an operator |
| Contract defect | Caps, upgradeability, `pause_agent`, staged envelopes starting small |
| Tax | Single-member DAO LLC is disregarded; JN reports income and expense; agents are not payees for tax purposes |

**6. Metrics.** Coverage ratio, COL per accepted task, runway days, spend by domain, holds and overrides, Assurance findings. All emit through the standard registry (`eam plan`, `eam coverage`) so any adopter reports the same series.

**7. Status.** Class A13 and the parameters above were adopted by the Principal on December 21, 2026 (`eam-layer/comms/approvals.yaml`, `treasury`; rule R-008). Payments begin on the date the Principal publishes, not before February 1, 2027, and only after counsel review (Wyoming DAO, tax, Maryland and Georgia ethics, securities) and the ledger hash chain (R2) are complete. Open: confirm the entity names and make the Wyoming filing.

*Sources in this repository:* `eam-layer/charter/SURSEA-AGENT-CHARTER-v1.2.md`; `protocols/EAM-PROTOCOL.md` (rewards, budget governance); `protocols/OPERATIONAL-CONTROLS.md` (OC-1 to OC-8); `eam-layer/comms/approvals.yaml` (A1 to A12); `eam-layer/security/CONTROLS.md` and `RED-TEAM-2026-12-06.md` (R1 to R10); `eam-layer/community/CORE-FUNDAMENTALS.md`; `eam/governor.py`, `eam/scorecard.py`.
