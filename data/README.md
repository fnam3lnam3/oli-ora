# Shared performance data

Each participating organization publishes one folder per month:

```
data/<org-pseudonym>/<YYYY-MM>/
  MANIFEST.yaml
  telemetry.jsonl      # pseudonymized EAM events, metadata only
  report.md            # optional: output of `eam report`
```

`MANIFEST.yaml`:

```yaml
org: a1b2c3d4e5f6          # pseudonym you choose; never your legal name unless you opt in
period: 2026-12
stage: 2                   # EAM build-up stage
harness: headlong          # or ora-private, langgraph, custom, ...
sector: professional-services
consent: true              # an authorized person approved publication
pseudonymized: true
contact_role: principal    # a role, not a name or email
notes: optional free text, no client or personal information
```

## How to contribute

1. Export events from your harness (any harness; see `integrations/`).
2. `export EAM_SALT=<private random string>`; keep it private and reuse it every month.
3. `eam pseudonymize raw.jsonl data/<org>/<YYYY-MM>/telemetry.jsonl`
4. `python scripts/validate_data.py && python scripts/boundary_check.py`
5. Open a pull request. CI re-runs both checks.

The allowlist in `eam/telemetry.py` drops every field that is not a typed metric, so message bodies, client matter content, and credentials cannot enter a dataset even if an exporter is careless. Do not contribute data from matters where publication of aggregate metadata would itself breach a confidentiality duty.
