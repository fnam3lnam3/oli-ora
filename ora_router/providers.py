"""Upstream clients. Both yield OpenAI-format streaming chunks (dicts)."""

from __future__ import annotations

import json
import logging
import threading
import urllib.error
import urllib.request
from collections.abc import Iterator

import anthropic

from ora_router.config import Provider, Target
from ora_router.translate import StreamTranslator, strip_thinking

log = logging.getLogger("ora_router")

_lock = threading.Lock()
# Request fields a local OpenAI-compatible runtime does not understand.
_OPENROUTER_ONLY = ("reasoning", "cache_control", "usage", "provider", "models", "route", "transforms")


class UpstreamError(Exception):
    def __init__(self, status: int, message: str, *, retryable: bool):
        super().__init__(message)
        self.status = status
        self.message = message
        self.retryable = retryable


def _client(provider: Provider) -> anthropic.Anthropic:
    with _lock:
        client = getattr(provider, "_sdk_client", None)
        if client is None:
            kwargs: dict = {"timeout": provider.timeout_s, "max_retries": 2}
            if provider.api_key():
                kwargs["api_key"] = provider.api_key()
            if provider.base_url:
                kwargs["base_url"] = provider.base_url
            client = provider._sdk_client = anthropic.Anthropic(**kwargs)  # type: ignore[attr-defined]
        return client


def _open(provider: Provider, params: dict, betas: list[str]):
    client = _client(provider)
    if betas:
        return client.beta.messages.create(**params, betas=betas, stream=True)
    return client.messages.create(**params, stream=True)


def open_anthropic(provider: Provider, params: dict, betas: list[str]):
    """Open a Messages stream, recovering from the two request shapes an account may reject."""
    for _ in range(3):
        try:
            return _open(provider, params, betas)
        except anthropic.BadRequestError as e:
            text = str(e).lower()
            if "fallback" in text and "fallbacks" in params:
                log.warning("provider %s rejected server-side fallbacks; turning them off", provider.name)
                provider.refusal_fallback = False
                params = {k: v for k, v in params.items() if k != "fallbacks"}
                betas = [b for b in betas if not b.startswith("server-side-fallback")]
            elif any(w in text for w in ("signature", "block_binding", "thinking")) and _has_thinking(params):
                log.warning("provider %s rejected replayed thinking; retrying without it", provider.name)
                params = strip_thinking(params)
                betas = [b for b in betas if not b.startswith("thinking-binding")]
            else:
                raise UpstreamError(400, _message(e), retryable=False) from e
        except anthropic.RateLimitError as e:
            raise UpstreamError(429, _message(e), retryable=True) from e
        except anthropic.APIStatusError as e:
            raise UpstreamError(e.status_code, _message(e), retryable=e.status_code >= 500) from e
        except anthropic.APIConnectionError as e:
            raise UpstreamError(502, f"upstream connection failed: {e}", retryable=True) from e
    raise UpstreamError(400, "upstream rejected the request after recovery attempts", retryable=False)


def _has_thinking(params: dict) -> bool:
    if isinstance(params.get("thinking"), dict) and "block_binding" in params["thinking"]:
        return True
    return any(b.get("type") in ("thinking", "redacted_thinking")
               for m in params["messages"] for b in m["content"])


def _message(e: anthropic.APIStatusError) -> str:
    body = getattr(e, "body", None)
    if isinstance(body, dict):
        return str((body.get("error") or {}).get("message") or body)[:800]
    return str(e)[:800]


def anthropic_chunks(target: Target, stream, price_for) -> Iterator[dict]:
    tr = StreamTranslator(target.slug, target.price, price_for)
    try:
        for event in stream:
            yield from tr.feed(event.model_dump())
    except anthropic.APIError as e:
        raise UpstreamError(502, f"upstream stream failed: {e}", retryable=False) from e
    yield from tr.finish()


# ------------------------------------------------------------------ OpenAI-compatible


def _flatten(content):
    if isinstance(content, list):
        if all(isinstance(b, dict) and b.get("type") == "text" for b in content):
            return "".join(b.get("text", "") for b in content)
        return [{k: v for k, v in b.items() if k != "cache_control"} if isinstance(b, dict) else b
                for b in content]
    return content


def openai_body(provider: Provider, body: dict, upstream_model: str) -> dict:
    out = dict(body)
    out["model"] = upstream_model
    out["stream"] = True
    if provider.local:
        for k in _OPENROUTER_ONLY:
            out.pop(k, None)
        out["stream_options"] = {"include_usage": True}
        out["messages"] = [
            {k: (_flatten(v) if k == "content" else v) for k, v in m.items()
             if k not in ("reasoning", "reasoning_details")}
            for m in body.get("messages") or [] if isinstance(m, dict)
        ]
    else:
        out.setdefault("usage", {"include": True})
    return out


def open_openai(provider: Provider, body: dict):
    headers = {"Content-Type": "application/json", "Accept": "text/event-stream"}
    if provider.api_key():
        headers["Authorization"] = f"Bearer {provider.api_key()}"
    req = urllib.request.Request(provider.base_url.rstrip("/") + "/chat/completions",
                                 data=json.dumps(body).encode(), headers=headers, method="POST")
    try:
        return urllib.request.urlopen(req, timeout=provider.timeout_s)
    except urllib.error.HTTPError as e:
        detail = e.read()[:800].decode("utf-8", errors="replace")
        raise UpstreamError(e.code, detail, retryable=e.code == 429 or e.code >= 500) from e
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise UpstreamError(502, f"upstream connection failed: {getattr(e, 'reason', e)}",
                            retryable=True) from e


def openai_chunks(resp) -> Iterator[dict]:
    with resp:
        for raw in resp:
            line = raw.decode("utf-8", errors="replace").strip()
            if not line.startswith("data:"):
                continue
            payload = line[5:].strip()
            if payload == "[DONE]":
                break
            try:
                yield json.loads(payload)
            except json.JSONDecodeError:
                continue
