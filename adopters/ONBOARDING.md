# Adopter Onboarding: EAM Multi-Site Study (Cohort 1)

For two to four teams joining in Q1 2027. Time commitment: about four hours to set up, then about thirty minutes per month.

## Eligibility

- Your organization is a Simbiot, or will be within 30 days. A Simbiot is a hybrid team of human and AI-backed teammates in which one or more organizational units are managed, or wholly operated, by an AI teammate. A unit is AI-managed when an AI teammate directs work that people or other agents carry out, and wholly AI-operated when AI teammates do the work end to end under a human principal.
- At least one persistent agent in production, or a firm plan to deploy one within 30 days.
- A named human Principal with authority to approve agent actions and data sharing.
- Ability to route LLM calls through `eam-proxy` or to call the governor in-process.

## Week 0: Baseline (before any EAM controls)

1. Record two weeks of baseline telemetry with your current setup (at minimum `task_assigned`, `task_completed`, `llm_call`).
2. Record human time spent supervising agents (`human_minutes` on completions, or a weekly estimate).

## Week 2: Adopt

1. Charter: fill `eam-layer/charter/CHARTER-TEMPLATE.md` (choose the point 8 clause); prepend it to every agent prompt.
2. Org chart: `eam validate` until clean.
3. Governor: put every LLM call behind it with a monthly cap you choose.
4. Gates: hold outbound messages, deletions, payments, and sharing for human approval.
5. Assurance: designate an audit agent (or, at Stage 1, a human reviewer) that reports only to the Principal.
6. Community fundamentals (draft, pending adoption): give every agent and human teammate `eam-layer/community/CORE-FUNDAMENTALS.md` to read and discuss with the Principal. Record questions and proposed revisions; the Principal adopts the final text.

## Monthly

1. `eam report` and review it with the Principal.
2. Pseudonymize and open a pull request to `data/` (optional but requested).
3. Fifteen-minute cohort call: what broke, what rule changed.

## What you get

- Your monthly scorecard and staffing recommendation.
- Cohort benchmarks (pseudonymized medians) for CPAT, HMPAT, on-time, and rework.
- Co-authorship acknowledgment in the multi-site paper (if you opt in).

## Pre-registered hypotheses (summary; full text in the paper, Section 7)

- H1: Governed agents hold monthly spend within plus or minus 10 percent of cap with no service outage days.
- H2: HMPAT falls at least 25 percent from baseline by month three without a rise in rework.
- H3: Hold precision rises over time as gates are tuned, and Operator utilization stays at or below 0.70.
- H4: The character index in month one predicts composite score in month three.
