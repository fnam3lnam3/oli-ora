# ora-router

A self-hosted, OpenRouter-compatible model gateway. Agents keep speaking the OpenRouter
chat-completions dialect; the gateway sends each call directly to Anthropic, to open-weight
models on your own hardware, or (optionally) on to OpenRouter, and enforces per-agent policy on the way.

## What it does

| Function | Detail |
|---|---|
| Drop-in endpoint | `POST /api/v1/chat/completions`, streaming and non-streaming, with OpenRouter's `reasoning`, `cache_control`, `reasoning_details` and `usage.cost` fields. Verified against the `harness` LLM client unmodified apart from the URL. |
| Direct Anthropic | Uses the official Anthropic SDK. No aggregator fee. Adaptive thinking, effort, signed thinking replay, tool calls, refusal fallbacks. |
| Local models | Any OpenAI-compatible runtime (Ollama, LM Studio, MLX server) on the Mac mini or Mac Studio. OpenRouter-only fields are stripped first. |
| Routing | Ordered rules by agent key, tenant, requested model, task header and whether tools are present; per-route effort, token cap and fallback chain. |
| Cost control | Prompt caching always on; one-hour cache TTL chosen automatically for agents that wake every 5 to 60 minutes; hourly and daily dollar ceilings per key that block or downgrade. |
| Keep-warm | During configured hours, re-reads each active agent's cached instructions and tools before the cache expires, using a zero-output request. Held in memory only; stops when a prefix goes unused, when the budget is reached, or when nothing is cached. |
| Segmentation | One key per agent, bound to a tenant, a model allowlist and a data class. A provider never receives data above its clearance. Fails closed. |
| Ledger | SQLite, metadata only (tokens, cache reads and writes, cost, latency). Prompts and completions are never stored or logged. |

## Quick start

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install --require-hashes -r requirements.lock   # or: pip install anthropic==2.18.0
cp config.example.toml config.toml

python -m ora_router keygen pmo --tenant operations   # prints the token once and a [keys.pmo] block
# paste the block into config.toml (replace the placeholder digest); repeat per agent

export ANTHROPIC_API_KEY=...        # a Claude Console API key; see "Credentials" below
python -m ora_router check --config config.toml
python -m ora_router serve --config config.toml
```

Point an agent at it:

```sh
OPENROUTER_BASE_URL=http://127.0.0.1:8788/api/v1    # after applying docs/harness-base-url.patch
OPENROUTER_API_KEY=sk-ora-...                       # the agent's ora-router token
```

See spend, cache hit rate and cold (uncached) calls per agent and model:

```sh
python -m ora_router report --config config.toml --hours 24
curl -H "Authorization: Bearer $ORA_ADMIN_TOKEN" 'http://127.0.0.1:8788/api/v1/usage?hours=1'
```

## Model names

| Requested | Served by |
|---|---|
| `anthropic/claude-opus-5.5`, `claude-opus-5-5`, `~anthropic/...`, `...:nitro` | Anthropic direct |
| `mini/<model>`, `studio/<model>` | The provider of that name, with `<model>` passed through |
| `openrouter/<vendor>/<model>` | OpenRouter passthrough |
| `ora/fast`, `ora/smart`, `ora/local` | Aliases defined in the config |

## Credentials

- Provider keys live in environment variables named in the config. Nothing secret is written to the repository.
- Client tokens are shown once by `keygen`; the config holds only their SHA-256 digests.
- Use a Claude Console API key for the Anthropic provider. Anthropic's terms do not permit consumer
  subscription (Pro or Max) OAuth tokens in third-party harnesses, so the gateway does not accept them.

## Deployment

- Mac mini or Mac Studio: `deploy/com.ora.router.plist` (launchd). Reach it from cloud-hosted agents over Tailscale.
- Render or any container host: `deploy/Dockerfile`. Run it as a private service beside the agents.
- One instance serves every tenant. Run a second instance only where a practice needs its own ledger and host.

## Limits

- Segmentation covers model access, provider clearance and spend. It does not govern the agents' own data stores.
- Keep-warm refreshes only the part of the system prompt the client marks with a cache breakpoint (the harness does this for its fixed instructions). Without one it replays the last request in full.
- `cache_ttl = "auto"` is a spacing heuristic. Confirm its effect in the report before relying on it.
- The price table is a snapshot (2026-11). Haiku 5.5's higher rate above 100K prompt tokens is not modeled.
- Tested against simulated upstreams, not yet against live provider accounts.
- No TLS termination: bind to loopback or a private network.

## Tests

```sh
python -m unittest discover -s tests -t .
```

Selection rationale and the cost analysis are in `docs/ASSESSMENT.md`.
