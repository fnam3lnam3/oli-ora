# EAM layer: charter, org chart, communication, approvals, security, learning and standard logging

A self-contained folder that adds the Ethical Agent Management (EAM) layer to any agent system, whatever harness runs it: an open-source framework, a proprietary platform, or a handful of scripts. It takes human or swarm inputs, governs how agents act on them, and produces the same logs and reports for every adopter so results can be pooled and studied.

Nothing here depends on a particular agent runtime, and nothing here is licensed Orin Labs code.

## What is in the folder

| Path | Purpose |
|---|---|
| `charter/` | Sursea Agent Charter v1.2 (ratified December 6, 2026), the superseded v1.1, and the adopter template |
| `org/` | Operations team org chart (roles first, names second) with the Chief of Staff, plus role notes |
| `comms/` | Who may message and instruct whom, the approval matrix, and the segmentation families (YAML plus notes) |
| `security/` | Controls tied to the team structure, and the duties of the human principal and operator |
| `learning/` | What changed since commissioning (footnoted), lessons, and the register of rules and freedoms |
| `telemetry/` | Standard metric registry and the logging and reporting plan every adopter starts with |
| `archive/` | Memorial files for decommissioned agents (template and rules) |
| `adapters/` | The contract any harness meets to sit under this layer |
| `community/` | Simbiot community core fundamentals (draft, pending PMO review and principal adoption) |
| `GLOSSARY.md` | Key terms, including Simbiot: a hybrid human and AI team with one or more units run by an AI teammate |

## Apply it to another team in five steps

1. Copy this folder into your repository, or run `eam init` to generate a filled copy for your own organization (`pip install -e .` from the toolkit root).
2. Replace names and namesakes in `org/` with your own. Keep the roles, layers and reporting lines.
3. Choose the point 8 data-handling clause in `charter/CHARTER-TEMPLATE.md` and prepend the charter to every agent's instructions.
4. Wire your harness to the contract in `adapters/ADAPTER-SPEC.md`: route model calls through the governor, hold the gated actions in `comms/approvals.yaml`, and emit the events listed in `telemetry/LOGGING-PLAN`.
5. Run `eam coverage` weekly. It names any agent that has not emitted a required event, so silent gaps are caught early.

## Standard logging and reporting

`telemetry/metrics.yaml` is the single registry of metrics, the events that feed them, their cadence and their audience. `eam init` turns it into a plan for your org chart: the events each agent must emit, and a daily, weekly, monthly and quarterly report schedule with an owner for each report. Any team that adopts the layer therefore starts collecting the same measures, which is what makes pooled, pseudonymized data comparable.

## Versions

Charter v1.2. Metric registry v1. See `MANIFEST.yaml`.
