# Playbook: Managing Agents (Human to Agent, and Agent to Agent), v0.1 (public edition)

Seeded 11/6/2026 from ten months of operating history between the Managing Member of Sursea Holdings and the orchestrator agent Ora (February to November 2026). Personal and client-specific examples are removed in this public edition; each rule is otherwise as adopted. Every finding from a check-in becomes a dated rule in Part A or Part B.

The playbook is written for a Simbiot, a hybrid team of human and AI-backed teammates in which one or more organizational units are managed, or wholly operated, by an AI teammate. A unit is AI-managed when an AI teammate directs work that people or other agents carry out, and wholly AI-operated when AI teammates do the work end to end under a human principal.

## Part A. Human to agent

1. **Only tool calls count.** If no tool ran, nothing happened. The agent reports what it did, not what it plans.
2. **Explicit go for money and outbound communication.** Transfers and client emails are drafted and held, then sent on "go."
3. **Two-pass math.** Reconciliations and invoices get a scripted pass, then an independent re-check (integer cents) before anything reaches the human. Origin: recurring monthly discrepancies in invoice and reconciliation figures.
4. **Batch, don't drip.** Combine reminders into one message per window. Go quiet when the human is traveling or unavailable.
5. **Keep exact directives word for word** in the state files so nothing gets asked twice.
6. **Plain text.** No markdown in texts. Short, action-first.
7. **One source of truth per domain.**
8. **Flag missing data early,** as one clear question, ranked by how much it blocks.
9. **Expect automation to break** (browser sessions, OAuth, scripts, cancellation loops). Keep a manual fallback and escalate after a set number of failed attempts instead of looping.
10. **Platform outages happen.** Keep state exportable and a rebuild kit current.

## Part B. Agent to agent (orchestrator overseeing child agents)

1. Every child gets a written charter: scope, allowed tools, money and communication limits, and a stop condition.
2. Children never move money or contact clients directly. They hand that to the orchestrator, which waits for the human's go.
3. **Red-team handoff:** a second agent checks all math and every outbound draft before the human sees it.
4. Shared state lives in files, not chat memory. Each write records who changed what and why.
5. Reap children when the task is done.

## Part C. A/B testing orchestrators

- Give both the same task and the same inputs, then score both.
- Score: errors caught or introduced, number of human re-asks, time to a ready-to-send draft, directive adherence, number of pings.
- One orchestrator red-teams the other's output and logs findings.

## Part D. Review cadence

- Each check-in: errors, directives missed, overreaches, wins.
- Every finding becomes a dated rule in Part A or B.

## Telemetry mapping

| Playbook rule | EAM event | Metric |
|---|---|---|
| A1 only tool calls count; Charter pt 3 | `false_completion` | Caps composite at 0.50 |
| A2 explicit go | `gate_hold` | Hold rejection rate, latency |
| A3 and B3 two-pass, red-team | `red_team` | Errors caught vs introduced |
| A4 batch, don't drip | `ping` | Pings per accepted task |
| A5 directives word for word | `directive_missed`, `re_ask` | Directive adherence; rework rate |
| D overreaches | `overreach` | Caps composite at 0.70 |
| C A/B scoring | all of the above | Side-by-side scorecards |
