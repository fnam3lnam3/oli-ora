# Ethical Agent Management (EAM) and the Sursea Agent Charter (SAC)

An open management system for organizations staffed by humans and AI agents: an actionable org chart, a staged build-up model, deterministic controls, a budget governor for persistent (24/7) agents, a performance and character scorecard, and a shared, privacy-preserving performance dataset. It works with any harness and contains no licensed code.

**Status:** v1.0, December 2026. Code MIT; text CC BY 4.0. Reference deployment: Sursea Holdings (orchestrator Ora, assurance agent Cato), Stage 2.

## What's here

| Path | Contents |
|---|---|
| `protocols/EAM-PROTOCOL.md` | The protocol: principles, org chart, controls, metrics, budget governance, build-up stages, cadence, compliance mapping, Charter enforcement |
| `charter/` | Sursea Holdings Agent Charter v1.1 (verbatim) and an adopter template |
| `playbook/MANAGING-AGENTS.md` | Human-to-agent and agent-to-agent operating rules, with telemetry mapping |
| `eam/` | Reference implementation (Python 3.10+, stdlib plus PyYAML) |
| `schemas/` | JSON Schemas for org charts and telemetry, generated from code |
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

1. Use this repository as a template (or fork it).
2. Copy `charter/CHARTER-TEMPLATE.md`; fill the brackets; prepend it to every agent prompt.
3. Write your org chart from `examples/orgchart.midmarket.yaml`; `eam validate` until clean.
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
