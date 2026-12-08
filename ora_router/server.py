"""HTTP server: an OpenRouter-compatible ``/api/v1/chat/completions`` endpoint.

Every request is authenticated, policy-checked (model allowlist, data class, budget),
routed, forwarded, and recorded in the ledger. Logs and the ledger hold metadata only.
"""

from __future__ import annotations

import hashlib
import json
import logging
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from ora_router import __version__
from ora_router.config import Config, ConfigError, Key, Route, Target, data_rank, glob_any
from ora_router.keepwarm import KeepWarm, send_ping
from ora_router.ledger import Ledger
from ora_router.pricing import cost_usd
from ora_router.providers import (UpstreamError, anthropic_chunks, open_anthropic, open_openai,
                                  openai_body, openai_chunks)
from ora_router.translate import BadRequest, collect, to_anthropic

log = logging.getLogger("ora_router")
CHAT_PATHS = ("/api/v1/chat/completions", "/v1/chat/completions")
POLL_MIN_S, POLL_MAX_S = 240.0, 3600.0


class Denied(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status, self.message = status, message


class CacheClock:
    """Pick the prompt-cache TTL from how a key's requests are spaced.

    Requests under five minutes apart keep the default cache warm for free. A key whose
    bursts are separated by 5 to 60 minutes (an agent waking on a schedule) is in polling
    mode: the one-hour TTL keeps its prefix cached across the gap.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._state: dict[str, tuple[float, bool]] = {}

    def ttl(self, ident: str, now: float | None = None) -> tuple[str, float | None]:
        now = time.time() if now is None else now
        with self._lock:
            last, polling = self._state.get(ident, (None, False))
            gap = None if last is None else now - last
            if gap is not None:
                if POLL_MIN_S < gap < POLL_MAX_S:
                    polling = True
                elif gap >= POLL_MAX_S:
                    polling = False
            self._state[ident] = (now, polling)
        return ("1h" if polling else "5m"), gap


def _input_chars(body: dict) -> int:
    return len(json.dumps(body.get("messages") or [], default=str))


def match_route(cfg: Config, key: Key, body: dict, task: str | None) -> Route | None:
    model = str(body.get("model") or "")
    for r in cfg.routes:
        m = r.match
        if "key" in m and not glob_any([m["key"]], key.name):
            continue
        if "tenant" in m and not glob_any([m["tenant"]], key.tenant):
            continue
        if "model" in m and not glob_any([m["model"]], model):
            continue
        if "task" in m and m["task"] != (task or ""):
            continue
        if "has_tools" in m and bool(body.get("tools")) != bool(m["has_tools"]):
            continue
        if "min_input_chars" in m and _input_chars(body) < m["min_input_chars"]:
            continue
        if "max_input_chars" in m and _input_chars(body) > m["max_input_chars"]:
            continue
        return r
    return None


def check_policy(key: Key, target: Target) -> None:
    if not glob_any(key.allow_models, target.slug):
        raise Denied(403, f"key {key.name!r} may not use model {target.slug!r}")
    if data_rank(key.data_class) > data_rank(target.provider.max_data_class):
        raise Denied(403, f"provider {target.provider.name!r} is not cleared for "
                          f"{key.data_class!r} data (key {key.name!r})")


class Gateway:
    def __init__(self, cfg: Config, ledger: Ledger | None = None):
        self.cfg = cfg
        self.ledger = ledger or Ledger(cfg.ledger)
        self.clock = CacheClock()
        self.keepwarm = KeepWarm(cfg.keepwarm, self.ledger, send_ping)

    def over_budget(self, key: Key) -> str | None:
        for limit, seconds, label in ((key.budget_usd_per_hour, 3600, "hour"),
                                      (key.budget_usd_per_day, 86400, "day")):
            if limit is not None and self.ledger.spend(key.name, seconds) >= limit:
                return f"budget of ${limit:.2f} per {label} reached for key {key.name!r}"
        return None

    def plan(self, key: Key, body: dict, task: str | None):
        """Decide which models to try, in order. Returns (route, candidates, note)."""
        requested = str(body.get("model") or "")
        if not requested:
            raise Denied(400, "model is required")
        route = match_route(self.cfg, key, body, task)
        slugs = [(route.to if route and route.to else requested), *(route.fallbacks if route else [])]
        note = route.name if route else "direct"
        reason = self.over_budget(key)
        if reason:
            if key.on_budget == "block":
                raise Denied(429, reason)
            slugs, note = [key.downgrade_to], "budget-downgrade"
        candidates, last = [], None
        for slug in slugs:
            try:
                target = self.cfg.resolve(slug)
                check_policy(key, target)
                candidates.append(target)
            except ConfigError as e:
                last = Denied(400, str(e))
            except Denied as e:
                last = e
        if not candidates:
            raise last or Denied(400, "no model available")
        return route, candidates, note

    def open(self, key: Key, body: dict, task: str | None):
        """Open an upstream stream. Returns (chunk iterator, info dict)."""
        route, candidates, note = self.plan(key, body, task)
        error: UpstreamError | None = None
        for target in candidates:
            prov = target.provider
            info = {"route": note, "provider": prov.name, "model": target.slug, "cache_ttl": None,
                    "gap_s": None, "target": target}
            try:
                if prov.kind == "anthropic":
                    mode = (route.cache_ttl if route and route.cache_ttl else self.cfg.default_cache_ttl)
                    ident = hashlib.sha256(f"{key.name}|{target.upstream}".encode()).hexdigest()
                    auto, gap = self.clock.ttl(ident)
                    ttl = auto if mode == "auto" else mode
                    info.update(cache_ttl=ttl, gap_s=gap)
                    params, betas = to_anthropic(
                        body, target.upstream, effort=route.effort if route else None, cache_ttl=ttl,
                        max_tokens_cap=route.max_tokens if route else None,
                        binding=prov.thinking_binding, refusal_fallback=prov.refusal_fallback)
                    stream = open_anthropic(prov, params, betas)
                    self.keepwarm.note(key, target, params, betas)
                    return anthropic_chunks(target, stream, self.cfg.prices.get), info
                out = openai_body(prov, body, target.upstream)
                if route and route.max_tokens:
                    out["max_tokens"] = min(int(out.get("max_tokens") or route.max_tokens), route.max_tokens)
                return openai_chunks(open_openai(prov, out)), info
            except UpstreamError as e:
                error = e
                log.warning("upstream %s failed status=%s retryable=%s", target.slug, e.status, e.retryable)
                if not e.retryable:
                    break
        raise error or UpstreamError(502, "no upstream available", retryable=False)

    def finalize_usage(self, usage: dict | None, info: dict) -> dict:
        """Make sure usage carries a cost, computing it from the price table when absent."""
        usage = dict(usage or {})
        if usage.get("cost") is None:
            details = usage.get("prompt_tokens_details") or {}
            cached = int(details.get("cached_tokens") or 0)
            prompt = int(usage.get("prompt_tokens") or 0)
            usage["cost"] = round(cost_usd(info["target"].price, uncached_input=max(prompt - cached, 0),
                                           cache_read=cached, cache_write_5m=0, cache_write_1h=0,
                                           output=int(usage.get("completion_tokens") or 0)), 8)
        return usage

    def record(self, key: Key, body: dict, info: dict, usage: dict, status: int, started: float,
               task: str | None) -> None:
        details = usage.get("prompt_tokens_details") or {}
        cost = usage.get("cost") or (usage.get("cost_details") or {}).get("upstream_inference_cost") or 0
        self.ledger.record(
            key=key.name, tenant=key.tenant, route=info.get("route"),
            requested_model=str(body.get("model") or ""), model=info.get("model"),
            provider=info.get("provider"), status=status,
            input_tokens=int(usage.get("prompt_tokens") or 0),
            output_tokens=int(usage.get("completion_tokens") or 0),
            cache_read=int(details.get("cached_tokens") or 0),
            cache_write=int(details.get("cache_write_tokens") or 0),
            cost_usd=float(cost), latency_ms=int((time.time() - started) * 1000),
            cache_ttl=info.get("cache_ttl"), gap_s=info.get("gap_s"), task=task)


def make_handler(gw: Gateway):
    cfg = gw.cfg

    class Handler(BaseHTTPRequestHandler):
        server_version = f"ora-router/{__version__}"

        def log_message(self, fmt, *args):
            log.debug("%s %s", self.address_string(), fmt % args)

        def _json(self, status: int, obj: dict) -> None:
            data = json.dumps(obj).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _error(self, status: int, message: str) -> None:
            self._json(status, {"error": {"message": message, "code": status}})

        def _key(self) -> Key | None:
            header = self.headers.get("Authorization") or ""
            if not header.lower().startswith("bearer "):
                return None
            return cfg.key_for_token(header[7:].strip())

        def do_GET(self):
            url = urlparse(self.path)
            if url.path == "/healthz":
                return self._json(200, {"ok": True, "version": __version__})
            key = self._key()
            if key is None:
                return self._error(401, "unauthorized")
            if url.path in ("/api/v1/models", "/v1/models"):
                slugs = sorted({f"anthropic/{m}" for m in cfg.prices if m.startswith("claude-")}
                               | set(cfg.aliases) | {r.to for r in cfg.routes if r.to})
                data = [{"id": s} for s in slugs if glob_any(key.allow_models, s)]
                return self._json(200, {"data": data})
            if url.path in ("/api/v1/key", "/api/v1/auth/key"):
                return self._json(200, {"data": {
                    "label": key.name, "usage": round(gw.ledger.spend(key.name, 86400), 4),
                    "usage_hour": round(gw.ledger.spend(key.name, 3600), 4),
                    "limit": key.budget_usd_per_day, "limit_hour": key.budget_usd_per_hour}})
            if url.path == "/api/v1/usage":
                try:
                    hours = float(parse_qs(url.query).get("hours", ["24"])[0])
                except ValueError:
                    return self._error(400, "hours must be a number")
                rows = gw.ledger.summary(key=None if key.admin else key.name, hours=hours)
                return self._json(200, {"hours": hours, "data": rows})
            return self._error(404, "not found")

        def do_POST(self):
            if urlparse(self.path).path not in CHAT_PATHS:
                return self._error(404, "use /api/v1/chat/completions")
            key = self._key()
            if key is None:
                return self._error(401, "unauthorized")
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                return self._error(400, "bad Content-Length")
            if n <= 0 or n > cfg.max_body_bytes:
                return self._error(413, "request body missing or too large")
            try:
                body = json.loads(self.rfile.read(n))
                if not isinstance(body, dict):
                    raise ValueError
            except ValueError:
                return self._error(400, "invalid JSON")
            task = self.headers.get("X-Ora-Task")
            started = time.time()
            info: dict = {}
            try:
                chunks, info = gw.open(key, body, task)
            except Denied as e:
                return self._error(e.status, e.message)
            except BadRequest as e:
                return self._error(400, str(e))
            except UpstreamError as e:
                gw.record(key, body, info, {}, e.status, started, task)
                return self._error(e.status, e.message)

            tag = {"route": info["route"], "provider": info["provider"], "cache_ttl": info["cache_ttl"]}
            if not body.get("stream"):
                try:
                    resp = collect(list(chunks))
                except UpstreamError as e:
                    gw.record(key, body, info, {}, e.status, started, task)
                    return self._error(e.status, e.message)
                resp["usage"] = gw.finalize_usage(resp.get("usage"), info)
                resp["ora"] = tag
                gw.record(key, body, info, resp["usage"], 200, started, task)
                return self._json(200, resp)

            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("X-Ora-Route", info["route"])
            self.end_headers()
            usage, status = {}, 200
            try:
                self.wfile.write(b": ORA PROCESSING\n\n")
                for chunk in chunks:
                    if chunk.get("usage"):
                        usage = chunk["usage"] = gw.finalize_usage(chunk["usage"], info)
                        chunk["ora"] = tag
                    self.wfile.write(b"data: " + json.dumps(chunk).encode() + b"\n\n")
                    self.wfile.flush()
                self.wfile.write(b"data: [DONE]\n\n")
            except UpstreamError as e:
                status = e.status
                err = {"error": {"message": e.message, "code": e.status}}
                self.wfile.write(b"data: " + json.dumps(err).encode() + b"\n\n")
            except (BrokenPipeError, ConnectionResetError):
                status = 499
            gw.record(key, body, info, usage, status, started, task)

    return Handler


def build_server(cfg: Config, ledger: Ledger | None = None) -> ThreadingHTTPServer:
    gw = Gateway(cfg, ledger)
    srv = ThreadingHTTPServer((cfg.host, cfg.port), make_handler(gw))
    srv.daemon_threads = True
    srv.gateway = gw  # type: ignore[attr-defined]
    gw.keepwarm.start()
    return srv
