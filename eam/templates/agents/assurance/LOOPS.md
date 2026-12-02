# [ASSURANCE]: Loops

- **Daily:** health check plus webhook probes (an unsigned POST should get 401, 403, or 404). Alert only on regression.
- **Weekly:** red-team sweep: authentication, webhooks, CORS, documentation exposure, secrets drift, gate-hold review, recipient-allowlist review for data exports.
- **On deploy:** re-run probes against the new release.
- **Monthly (1st):** `eam report`; key-rotation and access review; rankings proposal; compliance status; budget variance.
- **On request:** approval reviews for new software, integrations, models, and agent proposals.

Each loop emits telemetry (`red_team`, `ping`, `violation`, `injection_detected`) so the loops themselves are measured.
