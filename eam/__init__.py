"""Ethical Agent Management (EAM): reference implementation.

Modules:
    orgchart   Load and validate an EAM org chart; staffing and oversight math.
    scorecard  Per-agent and org-level performance metrics and composite scores.
    governor   Hierarchical token budget governor and model router.
    telemetry  Privacy-preserving telemetry events (metadata only) and aggregation.
    report     Monthly EAM report generation (Markdown and JSON).
    proxy      OpenAI-compatible budget-enforcing proxy (for Headlong and others).
"""

__version__ = "1.0.0"
