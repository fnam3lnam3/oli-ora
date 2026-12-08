# Assessment: gateway selection and cost diagnosis

Date: 2026-12-08. Sources are listed at the end; vendor and blog claims were not independently audited.

## 1. Decision

Build a small first-party gateway (this repository) on the official Anthropic SDK. Do not fork LiteLLM, Bifrost or Portkey.

## 2. Candidates

| Project | Strength | Disqualifier for this use |
|---|---|---|
| LiteLLM (Python) | Widest provider coverage, largest user base | Two PyPI supply-chain compromises reported in 2026 (versions 1.82.7 and 1.82.8 on March 24; later 1.107.0), each shipping a credential stealer. Very large dependency and code surface to audit for a firm holding privileged material. |
| Bifrost (Go) | Fast, fully open source | No OpenRouter dialect: `reasoning`, top-level `cache_control`, `reasoning_details` and `usage.cost` would each need a shim. A Go fork is a second codebase to maintain. |
| Portkey gateway (TypeScript) | Mature routing and guardrails | Acquired by Palo Alto Networks in May 2026; licence and roadmap for the open gateway are in flux. Same dialect gap. |
| Helicone gateway (Rust) | Good observability | Reported in maintenance mode after acquisition. |
| TensorZero (Rust) | Strong experimentation tooling | A full LLMOps platform; far more than required. |
| `eam-toolkit` proxy (yours) | Stdlib only, budget governor already written | Forwards to OpenRouter only, buffers streams, drops `reasoning` and `cache_control`. Its governor concepts are reused here. |

Decisive fact: the `harness` client depends on OpenRouter-specific request and response fields. No candidate
emits them, so every option required a translation layer. That layer is the bulk of the work, and once it
exists the remaining gateway is roughly 1,000 lines with one pinned, hash-locked dependency.

## 3. Where the money goes

Evidence: `sursea-agent-evals/data/ora1` (February to October 2026) and the harness source. Current-month logs were not available to this session, so the figures below are inference, to be confirmed with `ora-router report` after one day of traffic.

- September 2026: 4,429 calls, 279.8M input tokens, 3.8M output tokens, 86 percent cached, $421. Average prompt: about 63,000 tokens per call. Input, not output, is the bill.
- Every call runs on an Opus-class model, including memory summaries that need no tools.
- A warm 63K-token call on Opus 5.5 costs about $0.013 in cache reads. The same call cold costs about $0.31 in cache writes: 24 times more. An agent that wakes on a schedule more than five minutes apart pays the cold price on each wake. Roughly 19 cold wakes per hour equals $6 per hour.
- The harness places the changing memory block inside the system prompt, ahead of the conversation. Each memory change invalidates the cached conversation behind it.

## 4. Levers, in order of expected effect

| Lever | Mechanism | Where |
|---|---|---|
| One-hour cache TTL in polling mode | Cold rewrites become cache reads across 5 to 60 minute gaps | Gateway, automatic |
| Tool-free calls to Haiku 5.5 | $0.10 / $0.50 per million tokens against $4 / $20 | Gateway route `pmo-summaries` |
| Hourly dollar ceiling | Spend above the ceiling is downgraded or refused | Gateway key budget |
| Effort `medium` on agent turns | Fewer thinking tokens per turn | Gateway route `pmo-agent` |
| Direct Anthropic billing | Removes the aggregator's fee on credit purchases | Gateway provider |
| Local models for bulk, non-urgent work | Zero marginal cost on the Mac mini or Studio | Gateway routes, once models are installed |
| Move memory after the conversation | Stops memory edits from invalidating the cached history | Harness change, not yet made |
| Longer idle sleep | Fewer wakes | Bedrock `idle_backoff_max_minutes` |

Expected result if cold wakes are the dominant cost: a reduction on the order of 70 to 90 percent for the PMO agent.
If instead the context has grown well past 63K tokens or the agent is genuinely busy, expect 30 to 50 percent from
the first five rows, with the harness memory change needed for the rest. The hourly ceiling bounds the outcome either way.

## 5. Professional-responsibility note

Provider clearances in `config.example.toml` default to local-only for privileged data. Whether a hosted model
may receive client confidences is a Rule 1.6 judgment (see ABA Formal Opinion 512 and the state guidance in
`cato/compliance/MD_GA_BAR_ETHICS.md`); the gateway enforces whatever you decide, and fails closed.

## Sources

- LiteLLM compromise: https://docs.litellm.ai/blog/security-update-march-2026 ; https://snyk.io/articles/poisoned-security-scanner-backdooring-litellm ; https://socket.dev/blog/litellm-compromise
- Gateway landscape: https://geekflare.com/open-source/llm-gateway/ ; https://dev.to/kuldeep_paul/open-source-llm-gateways-for-production-which-one-fits-your-stack-in-2026-13lo
- Subscription tokens in third-party tools: https://www.theregister.com/2026/02/20/anthropic_clarifies_ban_third_party_claude_access
