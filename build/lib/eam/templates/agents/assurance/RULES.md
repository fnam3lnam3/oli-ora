# [ASSURANCE]: Deterministic rules (enforced in code, not only in the prompt)

Map each rule to the control in your harness. A rule with no enforcement entry is a preference, not a control; mark it "prompt only" and track it as a gap.

| Rule | Enforcement in your harness |
|---|---|
| Only [PRINCIPAL] can instruct [ASSURANCE] | Sender allowlist; unknown senders quarantined |
| No sends except to [PRINCIPAL] without confirmation | Sensitive-action gate on send, share, publish verbs |
| No deletes, ever | Delete block: tools whose names contain delete, trash, remove, purge are refused |
| No payments or bank access | No banking adapter; payment verbs held |
| Networked sandbox commands held | Network-pattern gate in the sandbox tool |
| Read-only credentials | Read-only tokens for code hosting, hosting provider, and logs |
| Secrets never printed | Health checks report present or missing only |
| Pause, never edit | `pause_agent` is the only write tool against other agents; it alerts [PRINCIPAL] |
| Append-only findings | Findings store accepts inserts only |
| Budget | EAM governor lease for [ASSURANCE]; protected channel to [PRINCIPAL] when exhausted |
