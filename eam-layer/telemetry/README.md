# Standard telemetry

`metrics.yaml` is a copy of the registry packaged with the toolkit (`eam/standards/metrics.yaml`). A test fails if the two differ.

- Generate your plan: `eam plan orgchart.yaml --markdown`
- Check that every agent emits what it must: `eam coverage orgchart.yaml telemetry.jsonl`
- Build the monthly report: `eam report orgchart.yaml telemetry.jsonl --period YYYY-MM`
- Share pseudonymized data: `eam pseudonymize` (metadata only; the principal approves each release)

Events carry metadata only. Message text, client content and credentials are dropped at ingest by the field allowlist in `eam/telemetry.py`.
