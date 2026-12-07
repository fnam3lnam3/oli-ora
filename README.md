# Ethical Agent Management (EAM) and the Sursea Agent Charter (SAC)

An open management system for organizations staffed by humans and AI agents: an actionable org chart, a staged build-up model, deterministic controls, a budget governor for persistent (24/7) agents, a performance and character scorecard, and a shared, privacy-preserving performance dataset. It works with any harness and contains no licensed code.

**Simbiot.** A Simbiot is a hybrid team of human and AI-backed teammates in which one or more organizational units are managed, or wholly operated, by an AI teammate. A unit is AI-managed when an AI teammate directs work that people or other agents carry out, and wholly AI-operated when AI teammates do the work end to end under a human principal. EAM is the management system for running a Simbiot. See `eam-layer/GLOSSARY.md`.

**Status:** v1.2, December 2026. Code MIT; text CC BY 4.0. Reference deployment: Sursea Holdings (orchestrator Ora, assurance agent Cato), Stage 2.

## What's here

| Path | Contents |
|---|---|
| `eam init` | One command scaffolds a new organization: filled charter, agent prompts (charter prepended), assurance rules and loops, org chart, governor config |
| `eam/templates/` | Charter template and role templates for Assurance, Orchestrator, and Specialist agents |
| `protocols/OPERATIONAL-CONTROLS.md` | OC-1 to OC-8: two-pass verification, complete-ledger rule, recipient allowlists, audit-based incident reports, per-message approval, movement windows, verbatim standing rules, post-execution confirmation |
| `protocols/EAM-PROTOCOL.md` | The protocol: principles, org chart, controls, metrics, budget governance, build-up stages, cadence, compliance mapping, Charter enforcement |
| `eam-layer/` | Harness-agnostic folder to copy or share: Charter v1.2 (ratified), org chart with Chief of Staff, communication, approvals and segmentation, security controls, learning log, standard metric registry |
| `playbook/MANAGING-AGENTS.md` | Human-to-agent and agent-to-agent operating rules, with telemetry mapping |
| `eam/` | Reference implementation (Python 3.10+, stdlib plus PyYAML) |
| `schemas/` | JSON Schemas: org chart and telemetry (generated from code); assurance finding and approval review |
| `integrations/` | Headlong (public harness) and private-runtime exporters |
| `data/` | Contributed monthly performance data, pseudonymized, metadata only |
| `sim/` | Reproducible Monte Carlo study of budget governance |
| `paper/`, `blog/` | Whitepaper and launch post |
| `LICENSE-BOUNDARY.md` | What is and is never in this repository |

## Quick start

```bash
pip install -e ".[dev]"
eam validate examples/orgchart.midmarket.yaml          # structure, stage, staffing math
eam route examples/governor.yaml ora --task-class legal  # model-routing decision
python examples/make_synthetic_telemetry.py > /tmp/t.jsonl
eam report examples/orgchart.sursea.yaml /tmp/t.jsonl --period 2026-11-SYNTHETIC --out /tmp/r
eam-proxy --config examples/governor.yaml               # budget-enforcing OpenAI-compatible proxy
pytest -q && python scripts/boundary_check.py
```

## Fork it for your organization

1. Use this repository as a template (or fork it), then `pip install -e .`.
2. Scaffold your organization:
   ```bash
   eam init my-org --org "Acme Advisory" --principal "Managing Partner" \
     --assurance Sentinel --orchestrator Atlas --specialist Intake="triage inbound" --budget 300
   ```
   This writes a filled charter, one `PROMPT.md` per agent (charter first, then role), assurance `RULES.md`, `LOOPS.md`, `TOOLS.md`, `orgchart.yaml`, and `governor.yaml`, and validates the org chart.
3. Enforce each row of the assurance `RULES.md` in code, adopt `protocols/OPERATIONAL-CONTROLS.md`, and `eam validate` after every org change.
4. Put every LLM call behind the governor: `eam-proxy` for any OpenAI-compatible client (Headlong, most frameworks), or call `eam.governor.Governor.decide()` in-process.
5. Emit telemetry from your harness. If your runtime is private or licensed, write a small exporter inside your private repo (pattern in `integrations/private-runtime/`); only the allowlisted JSONL leaves.
6. Each month: `eam report`, then optionally `eam pseudonymize` and open a pull request adding `data/<pseudonym>/<YYYY-MM>/`.

## The model in one page

- **Layers:** Principal (human) > Assurance (independent audit agent, reports only to the Principal) and Orchestrator > Specialists > Ephemeral swarm workers; human Operators clear gate holds.
- **Controls in code, not prompts:** sender gate, sensitive-action gate, delete and money blocks, budget ceilings, pause-only intervention by Assurance, append-only findings.
- **Metrics:** on-time, rework (including re-asks and missed directives), hold precision, CPAT (cost per accepted task), HMPAT (human minutes per accepted task), autonomy ratio, budget variance; character index (calibration, escalation judgment, candor). False completions and overreach cap the score; refusals are never penalized.
- **Build-up:** five stages, each earned with quantitative gates; Operator headcount set by queueing math (oversight utilization at or below 0.70).
- **Budget governor:** organization > agent > task ceilings, pace-based tier downgrades that spare high-risk work, a protected channel to the Principal when exhausted, and a think-interval that lengthens as budget tightens.

## Participate in the multi-site study

Teams adopting EAM can contribute monthly pseudonymized telemetry. See `adopters/ONBOARDING.md` and `data/README.md`.

## Citation

See `CITATION.cff`.
