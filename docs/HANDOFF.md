# Ora Router Handoff Log

As of 2026-12-08. Shared copy: https://claude.ai/artifact/2SxDWJ4md9XbVkc1y5dbwd (private to the owner until shared). Update both together.

A first-party OpenRouter-compatible gateway (ora-router) and two interim cost fixes are built, tested offline, and pushed to feature branches in three repositories. The harness and bedrock branches were merged to `main` on 2026-12-08 at the owner's direction (harness e8374a6, bedrock 2bf5c2b); the gateway itself is not deployed. Decisions 2 through 12 below remain open for the owner; decision 1 is closed.

## Links

| Item | Location | Head commit |
| --- | --- | --- |
| Originating Claude Code session | https://claude.ai/code/session_012abH9LN6HbLcd9qe91LVEQ | |
| Gateway (ora-router) | `fnam3lnam3/oli-ora`, branch `claude/local-openrouter-clone-6be6z2` | ef14735 plus this log |
| Harness interim fix | `fnam3lnam3/harness`, branch `claude/openrouter-cost-interim` | c599eb0 |
| Bedrock cost controls | `fnam3lnam3/bedrock`, branch `claude/cost-controls` | 5eb6383 |
| Selection rationale and cost diagnosis | `docs/ASSESSMENT.md` | |
| Quick start and configuration | `README.md`, `config.example.toml` | |

All three repositories are private. No pull requests are open.

## Work completed

The cost driver is cold cache wakes, not model routing. September 2026 logs show 4,429 calls averaging 63K input tokens. A cold 63K call on Opus 5.5 costs about $0.31 against $0.013 warm, so roughly 19 cold wakes an hour produces $6 an hour.

| Repository | Change | Effect |
| --- | --- | --- |
| oli-ora | ora-router: OpenRouter-dialect gateway calling the Anthropic API directly and local OpenAI-compatible runtimes | Removes the OpenRouter intermediary for Claude traffic; harness needs only a base URL change |
| oli-ora | Per-key tenants with data classes (public, internal, confidential, privileged) and model allowlists | Segments the law firm, mediation, marketing, estate, offtake and PMO agents; no key reaches every provider |
| oli-ora | Hourly and daily budgets per key with downgrade or block | PMO capped at $2.00 an hour and $25 a day in the example config, downgrading to Sonnet 5.5 |
| oli-ora | Automatic 1-hour cache TTL for polling callers; keep-warm pings during set hours | Converts cold wakes into cache reads at 0.05x input price |
| oli-ora | Tool-free summary route to Haiku 5.5; SQLite ledger holding metadata only | Cheaper summaries; spend reporting without storing prompt content |
| harness (main e8374a6) | `OPENROUTER_BASE_URL` override; current model id map; tool schemas in stable sorted order; tool results clipped at 60,000 characters | Lets the harness point at the gateway; stops cache invalidation from tool reordering; bounds context growth |
| bedrock (main 2bf5c2b) | Idle backoff ceiling lowered from 120 to 50 minutes | Idle wakes land inside the 1-hour cache window |
| bedrock | Default routine model set to Sonnet 5.5 for agents whose main model is Opus, Fable or Mythos | Scheduled check-ins run on Sonnet and escalate to the main model for substantive work |

Gateway selection: A first-party build was chosen over forking LiteLLM (two PyPI supply-chain compromises in 2026), Bifrost, Portkey, Helicone and TensorZero. Each would have needed the same OpenRouter-dialect translation layer. The reasoning is in `ASSESSMENT.md`.

## Verification status

Every change passes offline tests. Nothing has run against a live provider account or a deployed agent.

| Area | Tested | Not tested |
| --- | --- | --- |
| oli-ora | 20 unit tests pass; the real harness `llm.complete()` was driven through the gateway into a simulated Anthropic upstream (tool calls, signed thinking replay, cost reporting) | Live Anthropic API calls; keep-warm against real cache behavior; local runtime on the Mac mini |
| harness | 235 tests pass | 15 tests need a live OpenRouter key and errored before and after the change |
| bedrock | 24 targeted tests pass | One failure in `test_delete_agent_workflow` predates the change and is unrelated |

Three facts remain unknown. Whether harness commit 7099fea (5 December caching fix) is deployed on Render. What the cost logs show after October 2026. Whether Sonnet 5.5 check-ins miss work that Opus would have caught, which is a small risk to watch for one week.

## Open decisions

Decisions 2, 3 and 9 through 11 gate the Mac mini rollout. The remainder tune or extend the result.

| # | Decision | Recommendation | Consequence of deferral |
| --- | --- | --- | --- |
| 1 | Merge the harness branch, then the bedrock branch, to `main` | Done 2026-12-08: harness e8374a6, then bedrock 2bf5c2b. Both fast-forwards. Watch Render deploys and one day of spend before further changes | Closed |
| 2 | Gateway host (owner direction 2026-12-08: Mac mini over Tailscale, run redundantly and tested before OpenRouter is switched off) | Stage it: Gateway on the Mac mini with OpenRouter kept as a configured fallback provider and as the one-variable rollback (`OPENROUTER_BASE_URL` unset). Render-hosted agents are not on the tailnet, so they need Tailscale Funnel or a tailnet-joined relay to reach the mini | Gateway stays undeployed |
| 3 | Issue an Anthropic Console API key for the gateway | Required. Consumer subscription tokens are not permitted in third-party harnesses | Gateway cannot call Claude directly |
| 4 | Keep-warm window | Example is 08:00 to 19:00 Eastern, Monday to Friday, PMO key only; set to actual working hours | Pings run at placeholder hours or not at all |
| 5 | PMO budget ceiling and Haiku summary route | Start at $2.00 an hour, $25 a day, downgrade to Sonnet 5.5 | Example defaults apply |
| 6 | Routine model watch period | Review one week of Sonnet 5.5 check-ins for missed work; set `routine_model` to null per agent to opt out | Missed work, if any, goes unnoticed |
| 7 | Provider clearance for client-confidential matter (Model Rule 1.6; ABA Formal Op. 512) | Keep privileged law-firm and mediation traffic on local models until provider terms are reviewed | Example config already routes privileged traffic local only |
| 8 | Local model selection for Mac mini and Mac Studio | `qwen3:14b` is a placeholder; choose after measuring on the hardware | Privileged route has no working target |
| 9 | Gateway exposure to Render-hosted agents: Tailscale Funnel (public HTTPS, gateway keys still enforced) or a tailnet-joined relay on Render | Funnel for the test phase; relay once stable, to keep the gateway off the public internet | Ora cannot reach the Mac mini gateway |
| 10 | Redundancy design: standby gateway on Render, OpenRouter as fallback provider, or both | Both: Mac mini primary, Render standby, OpenRouter funded at a minimal balance until retirement criteria are met | A sleeping or offline mini takes Ora down |
| 11 | Test plan and OpenRouter retirement criteria | Point one low-stakes agent at the gateway for several days; compare the gateway ledger with the OpenRouter invoice; cut Ora over; retire OpenRouter after one clean week. Rollback is unsetting `OPENROUTER_BASE_URL` | OpenRouter is retired without evidence, or never |
| 12 | How Cato, Hamilton, Luca and Carnegie are billed (bedrock on OpenRouter, or Claude subscription sessions) | Check the OpenRouter Activity page by key and model, and Claude account usage; owner to confirm | Savings estimate and gateway scope stay uncertain |

One further change was identified and not made: Changing where the harness places its tiered memory block relative to the cached instructions. It alters prompt structure and warrants its own review.

## Handling rules for the next session

- Work only on the three named branches. Do not push to `main` or open a pull request without the owner's instruction.
- Merge order is harness, then bedrock. The bedrock default assumes the harness escalation path is present.
- Provider keys live in environment variables only. Client keys are stored as SHA-256 digests; generate them with `python -m ora_router keygen NAME --tenant TENANT`.
- No credentials were harvested from other sessions or machines, and none are in any repository.
- Run tests before any push: `python -m unittest discover -s tests -t .`
- Install from `requirements.lock` with hashes enforced. Do not add LiteLLM as a dependency.
- Update this file and the shared log together when a decision is made or a branch moves.

## Not accessible or not done

- The EAM framework session transcript could not be read. Access was refused as an untrusted device for an elevated session.
- The laptop folder `ora-source` was listed as not available to cloud sessions, so its files and logs were not reviewed.
- Cost data reviewed ends in October 2026 (`sursea-agent-evals`, `data/ora1`).
- Twilio, pCloud, Google Cloud storage and Google Workspace integration were not touched.
- How the Cato, Hamilton, Luca and Carnegie agents are billed was not established (decision 12). The Cato README says it runs on bedrock with Sonnet, which would bill OpenRouter under the organization key or its own `openrouter_key_env`; confirm on the OpenRouter Activity page by key.
- The gateway is not deployed, and no agent has been repointed to it.
