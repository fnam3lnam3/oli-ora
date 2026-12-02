# EAM with Headlong

[Headlong](https://github.com/laude-institute/headlong) (Laude Institute, Apache 2.0) is a Bash microharness for persistent agents: continuous background thought with exponential backoff when idle, an append-only trajectory, tiered context compaction, a file-based `mem` store, and `SKILL.md` skills. It supports Anthropic, OpenAI, Gemini, OpenRouter, and any OpenAI-compatible server.

Headlong's README, as reviewed in December 2026, does not ship a spend cap or model-routing policy. It recommends "a dedicated, spend-capped API key" and estimates "$1 to $2 an hour" at the Laude team's settings. A provider-side cap is a cliff: when it trips, the agent stops for the rest of the billing period, including on high-stakes work. EAM supplies the missing layer.

## Wiring

1. Start the governor proxy with your budget file:

   ```bash
   pip install -e .            # from the oli-ora repo root
   export EAM_UPSTREAM_API_KEY=...   # OpenRouter key (stays on this host)
   eam-proxy --config examples/governor.yaml --port 8787
   ```

2. Point Headlong at the proxy, one path per agent, in `~/.headlong/.env`:

   ```bash
   LLM_PROVIDER=openai-compatible
   LLM_API_URL=http://127.0.0.1:8787/a/ora/v1
   ```

   In Docker, use `http://host.docker.internal:8787/a/ora/v1`.

3. Optional: set a default task class per agent in the governor file (`default_task_class`). Background thought for an agent whose default class is `heartbeat` routes to the cheapest tier.

4. Watch spend: `curl http://127.0.0.1:8787/status`. The ledger (`ledger_path`) survives restarts and is replayed on boot.

## Behavior Headlong will see

- Model names are rewritten to the routed tier; `max_tokens` is clamped to fit the task ceiling.
- Each response carries an `eam` object: tier, downgrade flag, reason, cost, and a recommended minimum think interval. A small patch to Headlong's dispatcher can honor `min_think_interval_s` so background cognition slows as budget tightens; without it, the proxy still enforces the ceiling.
- When the lease is exhausted, calls return HTTP 429 with `type: eam_budget`. Messages tagged `X-EAM-Recipient: principal` still pass on the cheapest tier.
- Streaming requests are served as a single replayed SSE chunk so cost accounting stays exact.

## Memory and skills

Headlong's compaction and skills reduce tokens per call; the governor bounds calls times price. They compound. Report Headlong's compaction tier statistics alongside EAM's TPAT (tokens per accepted task) to separate the two effects.
