"""Configuration: providers, keys, routes. One TOML file, no secrets in it.

Secrets stay in the environment: each provider names the environment variable that
holds its API key, and each client key is stored only as a SHA-256 digest.
"""

from __future__ import annotations

import fnmatch
import hashlib
import os
import tomllib
from dataclasses import dataclass, field

from ora_router.pricing import DEFAULT_PRICES, FREE, Price

DATA_CLASSES = ("public", "internal", "confidential", "privileged")


class ConfigError(ValueError):
    pass


def data_rank(name: str) -> int:
    try:
        return DATA_CLASSES.index(name)
    except ValueError:
        raise ConfigError(f"unknown data class {name!r}; use one of {DATA_CLASSES}") from None


@dataclass
class Provider:
    name: str
    kind: str  # "anthropic" | "openai"
    base_url: str | None = None
    api_key_env: str | None = None
    max_data_class: str = "internal"
    local: bool = False  # a local runtime: strip OpenRouter-only request fields
    refusal_fallback: bool = True
    thinking_binding: str = "drop_block"  # "" turns the control off
    timeout_s: float = 600.0

    def api_key(self) -> str | None:
        return os.environ.get(self.api_key_env) if self.api_key_env else None


@dataclass
class Key:
    name: str
    token_sha256: str
    tenant: str
    data_class: str = "internal"
    allow_models: list[str] = field(default_factory=lambda: ["*"])
    budget_usd_per_hour: float | None = None
    budget_usd_per_day: float | None = None
    on_budget: str = "block"  # "block" | "downgrade"
    downgrade_to: str | None = None
    admin: bool = False


@dataclass
class Route:
    name: str
    match: dict
    to: str | None = None
    effort: str | None = None
    cache_ttl: str | None = None  # "5m" | "1h" | "auto"
    max_tokens: int | None = None
    fallbacks: list[str] = field(default_factory=list)


@dataclass
class Target:
    """A resolved model: which provider serves it and under what upstream id."""

    slug: str
    provider: Provider
    upstream: str
    price: Price


@dataclass
class Config:
    host: str
    port: int
    ledger: str
    max_body_bytes: int
    default_cache_ttl: str
    providers: dict[str, Provider]
    keys: dict[str, Key]
    routes: list[Route]
    aliases: dict[str, str]
    prices: dict[str, Price]
    keepwarm: object = None  # KeepWarmConfig

    # -- model resolution ---------------------------------------------------
    def resolve(self, slug: str) -> Target:
        """Map a requested slug to a provider and upstream model id.

        Accepts OpenRouter slugs (``anthropic/claude-opus-5.5``, with an optional
        ``~`` prefix or ``:suffix``), bare Anthropic ids, and ``<provider>/<model>``
        for any configured provider (``mini/qwen3:14b``).
        """
        seen = set()
        while slug in self.aliases and slug not in seen:
            seen.add(slug)
            slug = self.aliases[slug]
        clean = slug.lstrip("~")
        head, _, rest = clean.partition("/")
        if rest and head in self.providers and self.providers[head].kind != "anthropic":
            prov = self.providers[head]
            return Target(slug, prov, rest, self.prices.get(rest, FREE))
        if head == "anthropic" and rest:
            upstream = rest.split(":", 1)[0].replace(".", "-")
        elif not rest and clean.startswith("claude-"):
            upstream = clean
        else:
            raise ConfigError(f"no provider serves model {slug!r}")
        for prov in self.providers.values():
            if prov.kind == "anthropic":
                price = self.prices.get(upstream)
                if price is None:
                    raise ConfigError(
                        f"no price for {upstream!r}; add [prices.\"{upstream}\"] to the config"
                    )
                return Target(f"anthropic/{upstream}", prov, upstream, price)
        raise ConfigError("no provider of kind 'anthropic' is configured")

    # -- auth -----------------------------------------------------------------
    def key_for_token(self, token: str) -> Key | None:
        import hmac

        digest = hashlib.sha256(token.encode()).hexdigest()
        found = None
        for key in self.keys.values():  # no early exit: constant work per request
            if hmac.compare_digest(digest, key.token_sha256):
                found = key
        return found


def glob_any(patterns: list[str], value: str) -> bool:
    return any(fnmatch.fnmatchcase(value, p) for p in patterns)


def load(path: str) -> Config:
    with open(path, "rb") as f:
        raw = tomllib.load(f)
    server = raw.get("server", {})

    providers: dict[str, Provider] = {}
    for name, p in (raw.get("providers") or {}).items():
        kind = p.get("kind")
        if kind not in ("anthropic", "openai"):
            raise ConfigError(f"provider {name}: kind must be 'anthropic' or 'openai'")
        if kind == "openai" and not p.get("base_url"):
            raise ConfigError(f"provider {name}: base_url is required")
        prov = Provider(name=name, **p)
        data_rank(prov.max_data_class)
        providers[name] = prov
    if not providers:
        raise ConfigError("no [providers.*] configured")

    keys: dict[str, Key] = {}
    for name, k in (raw.get("keys") or {}).items():
        key = Key(name=name, **k)
        data_rank(key.data_class)
        if len(key.token_sha256) != 64:
            raise ConfigError(f"key {name}: token_sha256 must be a SHA-256 hex digest")
        if key.on_budget not in ("block", "downgrade"):
            raise ConfigError(f"key {name}: on_budget must be 'block' or 'downgrade'")
        if key.on_budget == "downgrade" and not key.downgrade_to:
            raise ConfigError(f"key {name}: on_budget='downgrade' needs downgrade_to")
        keys[name] = key
    if not keys:
        raise ConfigError("no [keys.*] configured; the gateway never serves anonymously")

    routes = [Route(**r) for r in raw.get("routes") or []]
    for r in routes:
        unknown = set(r.match) - {"key", "tenant", "model", "task", "has_tools", "min_input_chars",
                                  "max_input_chars"}
        if unknown:
            raise ConfigError(f"route {r.name}: unknown match field(s) {sorted(unknown)}")

    prices = dict(DEFAULT_PRICES)
    for model, p in (raw.get("prices") or {}).items():
        prices[model] = Price(float(p["input"]), float(p["output"]), float(p.get("cache_read", 0)))

    from ora_router.keepwarm import KeepWarmConfig

    try:
        keepwarm = KeepWarmConfig(**(raw.get("keepwarm") or {}))
    except (TypeError, ValueError) as e:
        raise ConfigError(str(e)) from None

    cfg = Config(
        host=server.get("host", "127.0.0.1"),
        port=int(server.get("port", 8788)),
        ledger=server.get("ledger", "ora-ledger.sqlite3"),
        max_body_bytes=int(server.get("max_body_mb", 32)) * 1024 * 1024,
        default_cache_ttl=server.get("cache_ttl", "auto"),
        providers=providers,
        keys=keys,
        routes=routes,
        aliases=dict(raw.get("aliases") or {}),
        prices=prices,
        keepwarm=keepwarm,
    )
    # Fail at startup, not on the first request, if a route or key names an unknown model.
    for r in routes:
        for slug in [r.to, *r.fallbacks]:
            if slug:
                cfg.resolve(slug)
    for k in keys.values():
        if k.downgrade_to:
            cfg.resolve(k.downgrade_to)
    return cfg
