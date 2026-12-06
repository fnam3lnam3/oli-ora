# Adapter contract: placing the EAM layer under any harness

A harness is conformant when it does these six things. None requires changing the harness's internals.

1. **Charter first.** The organization's charter is the first text in every agent's and sub-agent's instructions. An agent without it is not launched.
2. **Model calls through the governor.** Point the agent's OpenAI-compatible base URL at `eam-proxy`, or call `Governor.decide()` before each call. Budgets, tier routing and the protected channel to the principal follow.
3. **Gate the actions in `comms/approvals.yaml`.** Send, share, publish and payment verbs are held until the approver in the matrix decides. Deletes are refused.
4. **Segment by family.** Give each agent only the credentials, inboxes and stores listed for its family in `comms/segmentation.yaml`.
5. **Emit telemetry.** One metadata-only event at the moment of occurrence, using the schema in `schemas/telemetry_event.schema.json`, for every type in `telemetry/LOGGING-PLAN`.
6. **Keep assurance independent.** The assurance agent has read-only credentials, a private channel to the principal, and `pause_agent` as its only write tool.

Conformance check: `eam validate` on the org chart, `eam coverage` on a week of telemetry, and `python scripts/boundary_check.py` before any public push.
