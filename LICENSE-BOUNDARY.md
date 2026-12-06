# License Boundary

This repository is the public, duplicable layer of Ethical Agent Management (EAM) and the Sursea Agent Charter (SAC). It is designed so that anyone can fork it, run it on any agent harness, and publish performance data, without access to any licensed or private system.

## What is here (public, MIT for code, CC BY 4.0 for text)

- `eam/`: original, clean-room Python (stdlib plus PyYAML). Org-chart validation, staffing math, scorecard, budget governor, OpenAI-compatible proxy, telemetry allowlist, pseudonymization, reporting.
- `protocols/`, `eam-layer/`, `playbook/`, `paper/`, `blog/`: governance text.
- `eam/templates/`: charter and agent role templates (Assurance, Orchestrator, Specialist), written by Sursea Holdings as generalizations of its own agents' roles. They contain no runtime code, no production configuration, and no operational records.
- `schemas/`: JSON Schemas for telemetry and org charts (generated from the code) and for assurance findings and approval reviews.
- `integrations/`: wiring guides for public harnesses (Headlong).
- `data/`: pseudonymized, metadata-only performance data contributed by adopters.

## What is not here, and never will be

- The Ora agent runtime and backend. These are licensed to Sursea Holdings LLC on an exclusive, field-limited basis and are not redistributed.
- Any prompt, configuration, memory, client data, credential, or operational record from a production deployment.

## How private deployments report

A private deployment runs a small exporter inside its own private repository. The exporter reads its own database and writes EAM telemetry (the allowlisted, metadata-only JSONL defined in `schemas/telemetry_event.schema.json`). Only that file, pseudonymized, crosses into this repository. The exporter depends on this package's schema; this package depends on nothing private.

```
private repo (licensed runtime)            public repo (this one)
  agent runtime, DB, traces                  eam/ (schema, scoring, governor)
  exporter  ---- telemetry.jsonl ---->        data/<org>/<month>/ (pseudonymized)
```

## How a private runtime is governed without being shared

The budget governor runs as a separate public process (`eam-proxy`). A private runtime needs only a configurable model endpoint, which stays in the private repository, to send every model call through it. Governance flows in; telemetry flows out; code does not cross in either direction.

## Enforcement

`scripts/boundary_check.py` runs in CI on every push and pull request. It fails the build if a file imports or links licensed private code or contains strings that look like SSNs, real email addresses, phone numbers, bank account or routing numbers, private keys, or API tokens. Run it locally before every push.

## Third-party components referenced

- Headlong (Laude Institute), Apache 2.0: referenced and integrated through its public OpenAI-compatible provider setting; no Headlong code is copied here.
