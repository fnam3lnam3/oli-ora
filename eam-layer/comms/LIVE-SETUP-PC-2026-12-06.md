# Live team setup as practiced (PC session, December 6, 2026)

Source: the deploying organization's internal roster, cost rules and live agent configuration, read on December 5 and 6, 2026. Written for a public repository: no addresses, numbers, keys, vendor accounts, client facts or Directives content. Use this to reconcile `approvals.yaml`, `communication.yaml` and `segmentation.yaml`. Where the live setup differs from the baseline, the difference is marked **Gap**.

## 1. Roster (live and planned)

| Agent | Role | Status |
|---|---|---|
| Ora (Ora 2) | PMO and orchestrator; holding-level lead; every specialist reports to Ora | Live. Successor to Ora 1, which was run under a licensed third-party harness |
| Cato | CISO and internal auditor; runs monthly rankings | Live. Reports to the principal only (pt 9, 10) |
| Luca | Law-practice billing, trust accounting, retainers, receivables, reimbursements, sweeps. No outbound email | Launched December 3 |
| Hamilton | Tax and compliance across the organization's entities; payroll platform | Launched December 3 |
| Carnegie | Business development and network | Launched December 3 |
| Marshall | Practice support: engagement letters, intake and conflicts, redlines | Planned. Contract-review templates built as an unpushed draft on December 5 |
| Buffett and Morgan | Portfolio (view, no money movement) and lending; run combined | Planned |
| Edison, Sun, Socrates | IP portfolio; strategy and game theory; trainer | Planned |
| Theresa | Charitable activities | On hold |
| Two external assistants | Executive assistants on a third-party agent platform. One runs without EAM as the **control arm**; the other runs under EAM | External. EAM material never goes to the control. The EAM assistant does not receive the payment or bonus-pool design |

- **Chief of Staff:** planned for the future, spanning all of the principal's companies. Not launching yet. Until it does, Ora reports to the principal directly, and the Chief of Staff paths in `communication.yaml` are design only.
- Naming rule: each agent is named for the surname of an all-time leader in its field (Luca is the one first-name exception).
- No charter, no launch: the charter is block 1 of each specialist's instructions.
- **Gap:** Charter text was found in Luca's, Hamilton's and Carnegie's live instructions only. Ora's and Cato's stored instructions, configuration and memory carry no charter text.
- **Gap:** the roster still says Luca and Marshall get no client or trust data until a zero-data-retention deal exists. Ratified point 8 does not require one. The roster line is stale.

## 2. Communication and approvals as practiced

- **The principal's email reply is the approval.** No approval portal. A reply on the thread approves the agent action it answers.
- **Payroll edits (Hamilton):** Hamilton may view and pull reports at any time. Before any change it emails an edit request to the principal, Ora and Cato, and waits for the principal's written approval with Cato copied. **Gap:** the payroll platform cannot enforce this; it lives only in Hamilton's instructions.
- **Cato:** takes instructions from the principal only. Findings go to the principal first (pt 10c). Recognition and ranking points are verified by Cato or the principal, never self-reported.
- **Peer review pairs:** Luca with Hamilton (reimbursements, deductions); Marshall with Carnegie (engagement letters, intake). Matches `communication.yaml`.
- **Client data routing:** client data goes only to the principal's own addresses. Matches A2 in spirit; the live allowlist holds only the principal.
- **Cato design rules (from the commissioning prep):** sender gate on (only the principal instructs), sensitive-action gate strict (no sends except to the principal, no deletes, no payments, no sandbox network commands without confirmation), read-only credentials everywhere, never prints secret values, metadata only for privileged content, every finding cites evidence.
- **Not found in the internal records:** a written money-movement window, a per-counterparty strict-mode list, or SLA timeouts. **Gap** against `approvals.yaml` A1, A3 and the timeout defaults. Ask the principal before treating these as live.

## 3. Segmentation as practiced

- **Identities:** each launched agent has its own inbox and its own toll-free number. **Gap:** Cato still uses an inbox on an older subdomain because the mail provider plan caps inboxes at ten, all used. Agent-facing identities and texting registrations sit under a separate entity for the agent business (Enki), apart from the principal's other firms.
- **Payroll platform:** Hamilton has admin with payroll and reports (approval rule above). Cato has view-only reports.
- **Model provider:** one shared router key today. Per-agent capped keys are built but not switched on. **Gap** against per-family credentials.
- **Runtime:** all agents share one backend and one harness, isolated by agent configuration. Cato was proposed to move to a separate code organization and hosting account so the auditor cannot be changed by the system it audits. Not done.
- **Cato credentials (as designed):** read-only code-host token, read-only hosting key, read-only email, calendar and drive scopes, view-only payroll.

## 4. Cost rules (built, partly live)

Live since December 5: all five agents on a Sonnet-class model setting that keeps prompt caching working on the old runtime; a runtime fix for caching, longer idle sleep and an idle-streak counter are deployed to hosting but agents are still pinned to the old runtime version.

Built, not switched on: per-agent capped keys; a cheap model for scheduled check-ins only (anything beyond looking or sleeping is redone on the main model; message-triggered wakes start on the main model); a one-hour cache on fixed instructions and tools; memory capped near 12,000 tokens with progressive summaries; idle sleep that doubles after two idle check-ins, up to two hours.

Rules for agents (to add to instructions): check, act, sleep; don't loop; don't invent work; sleep until a due time; read only what you need; client-facing writing and approvals on the main model; never put secrets or privileged content in notes.

Target set by the principal: about $1 to $1.50 per agent per day. Not reachable at December 4 volume (about 900 calls a day); reachable with event-driven wakes, a cheap check-in model and capped calls per run.

## 5. Human operator duties as practiced

- Creates every agent account herself (passwords, phone verification) and every API key; agents and Claude never type passwords, codes or keys.
- Owns billing: provider budgets, caps and top-ups.
- Approves agent actions by email reply; ratifies charter changes; decides on Cato's findings.
- Build and troubleshooting work is done in a developer session with Claude Code, not by the agents, to save model spend.
- Code is pushed only on her explicit instruction. Runtime changes reach an agent only when it is moved to the new version, one agent at a time.
- Keys pasted into chat are rotated.

## 6. Metrics, logging and cadence

- **Per model call:** tokens in and out, cached tokens, cost, model, agent (usage table in the backend). Used on December 5 to find the caching failure.
- **Outbound email log, governance log and approval gate:** unchanged by the cost work.
- **Monthly:** Cato's rankings; Ora and Cato update each agent's biography log (pt 5).
- **Planned:** a daily cost line to the principal and an alert if cache share drops under 60 percent.
