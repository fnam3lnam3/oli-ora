# Reporting from a private or licensed runtime

If your agent runtime is proprietary or licensed (as the Ora runtime is for Sursea Holdings), do not copy it here. Instead, keep a small exporter in your private repository that maps your own records to EAM events and writes JSONL. The only contract is `schemas/telemetry_event.schema.json`.

## Pattern

| Your record | EAM event | Fields |
|---|---|---|
| Task, project, or ticket created | `task_assigned` | `task_id`, `due` |
| Task closed | `task_completed` | `on_time`, `accepted_first_pass` (if known), `human_minutes` (if known) |
| Task reopened | `task_reopened` | `task_id` |
| Held action awaiting approval | `gate_hold` | `tool_class`, `decision`, `latency_min`, `justified` (only if an operator labels it) |
| LLM usage record | `llm_call` | tokens, `cost_usd`, `model`, `tier` |
| Operator correction | `principal_correction` | `severity` |
| Audit result | `violation`, `overreach`, `false_completion` | `rule`, `severity` |

Never emit message bodies, tool arguments, task titles, client names, or finding text. The public allowlist drops unknown fields, but an exporter should not produce them in the first place.

## Sursea reference

The Sursea deployment's exporter is a Django management command in its private backend (`export_eam_telemetry --start YYYY-MM-DD --end YYYY-MM-DD --out eam.jsonl`). It maps projects, held actions, and usage records, and its unit tests assert that no content fields appear. Its output is validated against this repository's schema before pseudonymization.

## Put the governor in front of a private runtime

Most runtimes call one chat-completions endpoint. Make that endpoint configurable in your private code (one line, kept private) and point it at `eam-proxy`:

```bash
eam-proxy --config governor.yaml --port 8787            # public tool, runs beside the runtime
export <YOUR_RUNTIME>_LLM_URL=http://127.0.0.1:8787/a/<agent-id>/v1/chat/completions
```

The proxy enforces organization, agent, and task budgets, routes by task class and risk, and writes the ledger; `eam ledger` turns that ledger into `llm_call` telemetry. The Sursea deployment does this with a private environment variable in its licensed runtime; nothing of the runtime crosses into this repository.

## Validate before sharing

```bash
eam report your-orgchart.yaml eam.jsonl --period 2026-12 --out reports/
EAM_SALT=... eam pseudonymize eam.jsonl data/<pseudonym>/2026-12/telemetry.jsonl
python scripts/validate_data.py && python scripts/boundary_check.py
```
