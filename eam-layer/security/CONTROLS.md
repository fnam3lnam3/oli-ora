# Security and controls for this team structure

Controls are enforced in code where possible and labeled "prompt only" where not. Each maps to a telemetry event so its effect can be measured.

## Structural controls (from the org chart and Charter v1.2)

| Control | Applies to | Enforcement | Evidence |
|---|---|---|---|
| Assurance independence: reports to the principal only; takes no instructions from any agent (pt 10a, 10b) | CISO role | Org chart validator; sender allowlist on the CISO's inbound channel | `eam validate`; quarantined sender log |
| Findings stay private until the principal decides (pt 10c) | CISO role | Append-only findings store readable by the principal only | `approval_review` record |
| Recommend, never deploy (pt 10d) | CISO role | Read-only credentials; no deploy tools | Credential audit |
| Self-recusal (pt 10e) | CISO role | Matters about the CISO's own configuration, keys, budget or performance are routed to the principal | `approval_review` record |
| `pause_agent` is the only intervention (pt 10f) | CISO role | One write tool against other agents; alerts the principal; only the principal lifts a pause | `gate_hold` |
| New agent, model or tool starts sandboxed (pt 8) | All | Sandbox flag until vetted by the CISO and signed off by the principal | `approval_review` record |
| Agents run only on infrastructure the principal controls (pt 8) | All | Deployment allowlist; no third-party or "free" agents | Quarterly inventory |
| Segmentation by family | All | Per-family credentials, inboxes and stores (`comms/segmentation.yaml`) | `eam coverage`; credential audit |
| Chief of Staff directs operations only | Chief of Staff role | Validator rule; CISO channel carries no instruction authority | `eam validate` |
| Budget governor with a protected channel to the principal | All | `eam-proxy` leases per agent; the principal and CISO stay reachable when a budget is exhausted | Governor ledger |
| No deletes; secrets never printed; read-only by default | All | Delete verbs refused; health checks report present or missing only | Gate log |
| Injection treated as data | All | Content from inbound channels never carries instruction authority | `injection_detected` |

## Controls added after the red team of December 6, 2026

| Control | Closes | Enforcement |
|---|---|---|
| Per-agent proxy tokens; token valid only on its own path | One agent impersonating another and spending its lease | `eam-proxy` bearer check, hashes in the governor config |
| Routing hints clamped to per-agent policy; data class can only be raised | An agent claiming high risk to reach the frontier tier, or claiming public data to avoid restrictions | `agent_policy` in the governor |
| Protected channel capped per period | A header unlocking unlimited spend after a budget is exhausted | `protected_cap_usd` |
| Atomic budget reservation | Concurrent calls all passing the same budget check | `decide(reserve=True)` and `record(reservation_usd=...)` |
| Budget period rollover | A long-running proxy staying exhausted into the next month | `_maybe_roll` |
| Confidential policy by tier (`zdr_or_self_hosted` or `unrestricted`) | Charter point 8 clause not enforced in routing | Tier flags `zdr` and `self_hosted`; fail closed |
| Field allowlist on upstream requests | Provider-side routing fields bypassing the router | `FORWARD_FIELDS` |
| Token-shaped telemetry strings, length-capped | Message content leaking through free-text fields | `TOKEN_RE` in telemetry |
| Verification requires the assurance agent or principal, never the emitter | Self-verified recognition | `aggregate(..., verifiers=...)` |
| Candor credit capped at one per agent, task and kind | Farming the character index | `aggregate` |
| Time limits and fail-closed on every approval class; paused agents keep one protected message | Silent deadlocks and auto-approval | `comms/approvals.yaml` |
| Recusal paths for matters that concern assurance itself | Deadlock when approval requires the recused agent | A5 and A7 in `comms/approvals.yaml` |
| Assurance reads metadata by default; content only through a scoped, expiring grant | Over-broad audit access | A11 |
| Pause rate limit and mandatory evidence id | A compromised or mistaken auditor freezing the team | A12 |
| Boundary check scans new files, DOCX text and unreviewed file types | Leaks through untracked or binary files | `scripts/boundary_check.py` |

## Operational controls OC-1 to OC-8 by role

| Control | Primary owner | Checked by |
|---|---|---|
| OC-1 two-pass figures | Billing, trust accounting and tax roles | A second agent (peer-review pair), then the CISO samples |
| OC-2 complete-ledger rule | Billing and PMO roles | CISO audit of rebuilds |
| OC-3 recipient allowlist by data class | Every role that sends | Code gate; CISO audits blocks and misroutes |
| OC-4 incident reports from a full audit | The agent involved, with the CISO verifying completeness | CISO |
| OC-5 per-message outbound approval | Outreach and practice roles | Principal approves; CISO audits misses |
| OC-6 movement windows | Billing role queues; principal approves | Scheduler; CISO audits out-of-window attempts |
| OC-7 verbatim standing rules | PMO and Chief of Staff keep the store | Re-ask and directive-miss rates |
| OC-8 confirmation after execution | Role that executed | Principal |

Full text of each control: `protocols/OPERATIONAL-CONTROLS.md` in the toolkit root.

## Data handling

Point 8 of Charter v1.2 as ratified for Sursea: no signed zero-data-retention agreement is required; agents may work on confidential, privileged or trust data when the principal directs it; that data stays within the requested work and is never shared outside the firm. Other adopters choose their own clause in the charter template, and set `confidential_tiers` in the governor to match.
