# Adapter contract: placing the EAM layer under any harness

A harness is conformant when it does these six things. None requires changing the harness's internals.

1. **Charter first.** The organization's charter is the first text in every agent's and sub-agent's instructions. An agent without it is not launched.
2. **Model calls through the governor.** Point the agent's OpenAI-compatible base URL at `eam-proxy`, or call `Governor.decide()` before each call. Budgets, tier routing and the protected channel to the principal follow.
3. **Gate the actions in `comms/approvals.yaml`.** Send, share, publish and payment verbs are held until the approver in the matrix decides. Deletes are refused.
4. **Segment by family.** Give each agent only the credentials, inboxes and stores listed for its family in `comms/segmentation.yaml`.
5. **Emit telemetry.** One metadata-only event at the moment of occurrence, using the schema in `schemas/telemetry_event.schema.json`, for every type in `telemetry/LOGGING-PLAN`.
6. **Keep assurance independent.** The assurance agent has read-only credentials, a private channel to the principal, and `pause_agent` as its only write tool.

## Security requirements (from the red team)

7. **Authenticate every agent to the proxy.** One bearer token per agent, stored as a hash in the governor config. A token works only on its own agent's path. Raw tokens live in a private, git-ignored file and are never given to another agent. Without an `auth` section the proxy serves loopback only.
8. **Routing hints are not authority.** Task class, risk and data class arrive as hints and are clamped to the agent's policy. A hint can raise the data class, never lower it, and the protected channel is capped.
9. **Telemetry is written by the harness, not by agents.** The emitter and the store must be outside any agent's tool reach, with append-only access. Verification fields (`verified_by`) count only when they name the assurance agent or the principal and are not the emitting agent.
10. **Fail closed.** An unknown agent, an unpermitted tier for confidential data, a held action without approval, and an expired approval window all refuse. None auto-approves.
11. **Forward only an allowlist of request fields** to the model provider, so provider-side routing fields cannot bypass the router.
12. **No content in telemetry.** String fields are short tokens (identifiers, categories), never prose.

Conformance check: `eam validate` on the org chart, `eam coverage` on a week of telemetry, and `python scripts/boundary_check.py` before any public push.
