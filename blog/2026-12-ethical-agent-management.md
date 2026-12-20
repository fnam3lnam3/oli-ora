---
title: "Your AI Agents Need an Org Chart, a Budget, and an Auditor"
author: "Juliana Neelbauer"
date: "December 2026"
---

AI agents are no longer chat windows. They run all night, hold credentials, send email, reconcile accounts, and spend money on every thought. Most organizations deploying them have no answer to the questions any manager would ask of a new hire: Who does it report to? What can it do without asking? What does it cost? How do we know it's good, and how do we know it's honest when it isn't?

We've spent the past year running a small agent team across a law firm and three affiliated companies. Today we're releasing the management system we built to answer those questions, as an open framework anyone can fork: **Ethical Agent Management (EAM)**, and the **Sursea Agent Charter** it implements.

We call an organization like ours a **Simbiot**: a hybrid team of human and AI-backed teammates in which one or more units are managed, or wholly operated, by an AI teammate. EAM is how we run ours.

## Five ideas

**1. One accountable human, and an auditor the boss doesn't control.** Every EAM organization has exactly one human Principal. Once you run two or more persistent agents, you must also run an independent assurance agent that reports only to the Principal, audits everyone else, recuses itself from its own review, and has exactly one power: it can pause an agent, with evidence, and only the human can lift the pause. Ours is named Cato. The agent that runs operations, Ora, can't give Cato instructions.

**2. Controls in code, not in the prompt.** A rule that lives only in a system prompt is a preference. EAM's limits sit outside the model: outbound messages, deletions, payments, and sharing are held for human approval; unknown senders are quarantined; deletion tools are refused outright. New tools inherit the gates automatically because they're classified by the verbs in their names.

**3. A budget governor, not a spending cap.** Persistent agents think between tasks, and that background thought is most of the bill. Open-source harnesses recommend a spend-capped API key, which works until the cap trips and the agent goes dark mid-month. EAM's governor routes each call by task type and risk, slows background thought as budget tightens, steps routine work down to cheaper models when spending runs ahead of pace, keeps high-risk work on the best model, and always lets the agent reach its human. In our simulation of a 24/7 agent at $150 a month, a hard cap served 37 percent of tasks and left the agent offline for 17 days; the governor served 98 percent with no downtime.

**4. Measure honesty, not just output.** Our charter says that saying "done" when the work isn't done is the most serious failure an agent can commit, so the scorecard caps any agent that does it, no matter how productive. Refusing an unethical or out-of-scope task is never penalized. We track calibration (does its stated confidence match reality?), escalation judgment, and self-reported errors. And we measure the number most AI ROI claims ignore: human minutes per accepted task, the real cost of supervising autonomy.

**5. Earn autonomy in stages.** EAM defines five stages, from copilot to swarm, each unlocked by measured performance. Human approver headcount is set by queueing math: once reviewers are more than 70 percent busy, approval delays and rubber-stamping climb fast, so you add a reviewer before that point, not after an incident.

## Open by design, including for those who can't open their stack

Many organizations with the most to teach about running agents can't publish their runtime. Ours is licensed. So EAM draws its open-source boundary through data, not code. The public repository contains only original tools; private deployments run a small exporter that emits metadata-only telemetry (no message content, no client data, no prompts), pseudonymize it, and contribute it to a shared dataset. A CI check rejects anything that looks like licensed code or personal identifiers.

## What we're asking

If you run agents, or plan to, fork the repository, adopt the charter template, and put your model calls behind the governor. We're recruiting two to four teams for a first multi-site cohort with pre-registered hypotheses: governed spend within 10 percent of cap with zero outage days, a 25 percent drop in human supervision time per task by month three, and a test of whether an agent's character in month one predicts its performance in month three.

The full paper, code, and simulation are in the repository. We'd rather be corrected in public than be confident in private.
