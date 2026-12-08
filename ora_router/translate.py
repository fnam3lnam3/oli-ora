"""Translate between the OpenRouter chat-completions dialect and the Anthropic Messages API.

Inbound: OpenAI-format messages and tools plus OpenRouter's extensions (``reasoning``,
top-level ``cache_control``, ``reasoning_details`` on assistant turns).
Outbound: OpenAI-format streaming chunks carrying ``reasoning``, ``reasoning_details``
(with signatures, so thinking can be replayed), tool-call fragments, and a usage object
shaped like OpenRouter's, including ``cost``.
"""

from __future__ import annotations

import json
import time
import uuid

from ora_router.pricing import Price, cost_usd

FORMAT = "anthropic-claude-v1"
FORCE_TOOL_NOTE = "Call at least one of the available tools in every response."
DEFAULT_MAX_TOKENS = 16000

_NO_FORCED_TOOL = ("claude-opus-5-5", "claude-sonnet-5-5", "claude-fable-5-1", "claude-fable-5-2",
                   "claude-mythos-5-1", "claude-mythos-5-2")
_THINKING_ALWAYS_ON = ("claude-opus-5-5", "claude-sonnet-5-5", "claude-fable", "claude-mythos")
_LEGACY_THINKING = ("-3-", "-4-0", "-4-1", "-4-5", "-4-2025")
_REFUSAL_FALLBACK = ("claude-fable-5-2", "claude-fable-5-1", "claude-opus-5-5", "claude-opus-5",
                     "claude-sonnet-5-5")
_EFFORTS = {"minimal": "low", "low": "low", "medium": "medium", "high": "high", "xhigh": "xhigh",
            "max": "max"}
_STOP = {"end_turn": "stop", "stop_sequence": "stop", "pause_turn": "stop", "tool_use": "tool_calls",
         "max_tokens": "length", "refusal": "content_filter"}


class BadRequest(ValueError):
    """The client request cannot be translated."""


def forced_tool_rejected(model: str) -> bool:
    return model.startswith(_NO_FORCED_TOOL)


def binding_supported(model: str) -> bool:
    return model.startswith(_NO_FORCED_TOOL)


def refusal_fallback_supported(model: str) -> bool:
    return model in _REFUSAL_FALLBACK


def _legacy(model: str) -> bool:
    return any(tag in model for tag in _LEGACY_THINKING)


def effort_from_reasoning(reasoning: dict | None, max_tokens: int | None) -> str | None:
    """OpenRouter ``reasoning`` -> an effort level, ``"none"``, or None (provider default)."""
    if not isinstance(reasoning, dict):
        return None
    effort = reasoning.get("effort")
    if effort == "none" or reasoning.get("enabled") is False:
        return "none"
    if effort in _EFFORTS:
        return _EFFORTS[effort]
    budget = reasoning.get("max_tokens")
    if isinstance(budget, int) and max_tokens:
        ratio = budget / max_tokens
        return "xhigh" if ratio >= 0.9 else "high" if ratio >= 0.65 else "medium" if ratio >= 0.35 else "low"
    return None


# --------------------------------------------------------------------------- request


def _text_blocks(content, ttl: str | None) -> list[dict]:
    if content is None:
        return []
    if isinstance(content, str):
        return [{"type": "text", "text": content}] if content else []
    out = []
    for block in content:
        if not isinstance(block, dict):
            raise BadRequest("message content blocks must be objects")
        kind = block.get("type")
        if kind == "text":
            if not block.get("text"):
                continue
            new = {"type": "text", "text": block["text"]}
        elif kind == "image_url":
            url = (block.get("image_url") or {}).get("url", "")
            if url.startswith("data:"):
                head, _, data = url.partition(",")
                media = head[5:].split(";")[0] or "image/png"
                new = {"type": "image", "source": {"type": "base64", "media_type": media, "data": data}}
            else:
                new = {"type": "image", "source": {"type": "url", "url": url}}
        else:
            raise BadRequest(f"unsupported content block type {kind!r}")
        cc = block.get("cache_control")
        if isinstance(cc, dict):
            new["cache_control"] = _cache_control(cc.get("ttl"), ttl)
        out.append(new)
    return out


def _cache_control(own_ttl: str | None, ttl: str | None) -> dict:
    """A marker's TTL. A 1-hour request upgrades every marker: longer TTLs must come first."""
    chosen = "1h" if "1h" in (own_ttl, ttl) else None
    return {"type": "ephemeral", "ttl": "1h"} if chosen else {"type": "ephemeral"}


def _thinking_blocks(details) -> list[dict]:
    out = []
    for d in details or []:
        if not isinstance(d, dict):
            continue
        if d.get("type") == "reasoning.text" and d.get("signature"):
            out.append({"type": "thinking", "thinking": d.get("text") or "", "signature": d["signature"]})
        elif d.get("type") == "reasoning.encrypted" and d.get("data"):
            out.append({"type": "redacted_thinking", "data": d["data"]})
    return out


def _append(messages: list[dict], role: str, blocks: list[dict]) -> None:
    if not blocks:
        return
    if messages and messages[-1]["role"] == role:
        messages[-1]["content"].extend(blocks)
    else:
        messages.append({"role": role, "content": list(blocks)})


def to_anthropic(
    body: dict,
    model: str,
    *,
    effort: str | None = None,
    cache_ttl: str = "5m",
    max_tokens_cap: int | None = None,
    replay_thinking: bool = True,
    binding: str = "",
    refusal_fallback: bool = False,
) -> tuple[dict, list[str]]:
    """Build Messages API parameters. Returns ``(params, betas)``."""
    ttl = "1h" if cache_ttl == "1h" else None
    system: list[dict] = []
    messages: list[dict] = []
    raw = body.get("messages")
    if not isinstance(raw, list) or not raw:
        raise BadRequest("messages must be a non-empty list")

    for msg in raw:
        if not isinstance(msg, dict):
            raise BadRequest("each message must be an object")
        role = msg.get("role")
        if role in ("system", "developer"):
            blocks = _text_blocks(msg.get("content"), ttl)
            if messages:  # a system message after the conversation started
                _append(messages, "user", blocks)
            else:
                system.extend(blocks)
        elif role == "user":
            _append(messages, "user", _text_blocks(msg.get("content"), ttl))
        elif role == "assistant":
            blocks = _thinking_blocks(msg.get("reasoning_details")) if replay_thinking else []
            blocks += _text_blocks(msg.get("content"), ttl)
            for tc in msg.get("tool_calls") or []:
                fn = tc.get("function") or {}
                args = fn.get("arguments") or "{}"
                try:
                    parsed = json.loads(args) if isinstance(args, str) else args
                except json.JSONDecodeError:
                    parsed = {"_raw": args}
                if not isinstance(parsed, dict):
                    parsed = {"value": parsed}
                blocks.append({"type": "tool_use", "id": tc.get("id") or f"toolu_{uuid.uuid4().hex}",
                               "name": fn.get("name", ""), "input": parsed})
            _append(messages, "assistant", blocks)
        elif role == "tool":
            content = msg.get("content")
            result = {"type": "tool_result", "tool_use_id": msg.get("tool_call_id", ""),
                      "content": content if isinstance(content, str) else _text_blocks(content, ttl)}
            _append(messages, "user", [result])
        else:
            raise BadRequest(f"unsupported message role {role!r}")
    if not messages:
        raise BadRequest("at least one non-system message is required")

    try:
        max_tokens = int(body.get("max_tokens") or body.get("max_completion_tokens") or DEFAULT_MAX_TOKENS)
    except (TypeError, ValueError):
        raise BadRequest("max_tokens must be an integer") from None
    if max_tokens_cap:
        max_tokens = min(max_tokens, max_tokens_cap)

    params: dict = {"model": model, "max_tokens": max_tokens, "messages": messages}
    betas: list[str] = []

    tools = body.get("tools") or []
    if tools:
        params["tools"] = []
        for t in tools:
            fn = t.get("function") if isinstance(t, dict) else None
            if not fn or not fn.get("name"):
                raise BadRequest("each tool needs function.name")
            tool = {"name": fn["name"], "description": fn.get("description", ""),
                    "input_schema": fn.get("parameters") or {"type": "object", "properties": {}}}
            if isinstance(t.get("cache_control"), dict):
                tool["cache_control"] = _cache_control(t["cache_control"].get("ttl"), ttl)
            params["tools"].append(tool)
        choice = body.get("tool_choice")
        forced = None
        if choice == "none":
            params["tool_choice"] = {"type": "none"}
        elif choice == "required":
            forced = {"type": "any"}
        elif isinstance(choice, dict) and (choice.get("function") or {}).get("name"):
            forced = {"type": "tool", "name": choice["function"]["name"]}
        if forced:
            if forced_tool_rejected(model):
                # These models return a 400 on forced tool use; steer from the prompt instead.
                note = FORCE_TOOL_NOTE if forced["type"] == "any" else f"Call the `{forced['name']}` tool."
                system.append({"type": "text", "text": note})
            else:
                params["tool_choice"] = forced

    if system:
        params["system"] = system

    # Thinking and effort.
    requested = effort or effort_from_reasoning(body.get("reasoning"), max_tokens)
    if _legacy(model):
        budget = (body.get("reasoning") or {}).get("max_tokens") if requested != "none" else None
        if isinstance(budget, int) and budget >= 1024 and max_tokens > budget:
            params["thinking"] = {"type": "enabled", "budget_tokens": budget}
    else:
        if requested == "none":
            if model.startswith(_THINKING_ALWAYS_ON):
                requested = "low"
            else:
                params["thinking"] = {"type": "disabled"}
                requested = None
        if "thinking" not in params:
            thinking: dict = {"type": "adaptive", "display": "summarized"}
            if binding and binding_supported(model):
                thinking["block_binding"] = {"prefix_mismatch_behavior": binding}
                betas.append("thinking-binding-controls-2026-08-01")
            params["thinking"] = thinking
        if requested:
            if requested == "xhigh" and "-4-6" in model:
                requested = "high"
            params["output_config"] = {"effort": requested}

    fmt = body.get("response_format")
    if isinstance(fmt, dict) and fmt.get("type") == "json_schema" and not _legacy(model):
        schema = (fmt.get("json_schema") or {}).get("schema")
        if schema:
            params.setdefault("output_config", {})["format"] = {"type": "json_schema", "schema": schema}

    stop = body.get("stop")
    if stop:
        params["stop_sequences"] = [stop] if isinstance(stop, str) else list(stop)

    # Prompt caching is always on: automatic breakpoint on the growing conversation tail.
    params["cache_control"] = {"type": "ephemeral", "ttl": "1h"} if ttl else {"type": "ephemeral"}

    if refusal_fallback and refusal_fallback_supported(model):
        params["fallbacks"] = "default"
        betas.append("server-side-fallback-2026-07-01")
    return params, betas


def strip_thinking(params: dict) -> dict:
    """Drop replayed thinking blocks and binding controls (recovery after a signature 400)."""
    out = dict(params)
    out["messages"] = []
    for m in params["messages"]:
        blocks = [b for b in m["content"] if b.get("type") not in ("thinking", "redacted_thinking")]
        if blocks:
            out["messages"].append({"role": m["role"], "content": blocks})
    if isinstance(out.get("thinking"), dict):
        out["thinking"] = {k: v for k, v in out["thinking"].items() if k != "block_binding"}
    return out


# --------------------------------------------------------------------------- response


class StreamTranslator:
    """Turn Anthropic stream events (as dicts) into OpenAI-format chunks."""

    def __init__(self, slug: str, price: Price, price_for=None):
        self.id = f"gen-{uuid.uuid4().hex}"
        self.slug = slug
        self.price = price
        self.price_for = price_for or (lambda _model: None)
        self.created = int(time.time())
        self.model = slug
        self.finish_reason = ""
        self.stop_details = None
        self._tool_index: dict[int, int] = {}
        self._usage: dict = {}
        self._first = True

    def _chunk(self, delta: dict, finish: str | None = None) -> dict:
        if self._first:
            delta = {"role": "assistant", **delta}
            self._first = False
        return {"id": self.id, "object": "chat.completion.chunk", "created": self.created,
                "model": self.model,
                "choices": [{"index": 0, "delta": delta, "finish_reason": finish}]}

    def _merge_usage(self, usage: dict | None) -> None:
        for k, v in (usage or {}).items():
            if v is not None:
                self._usage[k] = v

    def feed(self, ev: dict) -> list[dict]:
        kind = ev.get("type")
        if kind == "message_start":
            message = ev.get("message") or {}
            upstream = message.get("model")
            if upstream:
                self.model = f"anthropic/{upstream}"
                self.price = self.price_for(upstream) or self.price
            self._merge_usage(message.get("usage"))
            return []
        if kind == "content_block_start":
            block, idx = ev.get("content_block") or {}, ev.get("index", 0)
            if block.get("type") == "tool_use":
                n = self._tool_index[idx] = len(self._tool_index)
                return [self._chunk({"tool_calls": [{"index": n, "id": block.get("id"), "type": "function",
                                                     "function": {"name": block.get("name"), "arguments": ""}}]})]
            if block.get("type") == "redacted_thinking":
                return [self._chunk({"reasoning_details": [{"type": "reasoning.encrypted", "index": idx,
                                                            "format": FORMAT, "data": block.get("data")}]})]
            return []
        if kind == "content_block_delta":
            delta, idx = ev.get("delta") or {}, ev.get("index", 0)
            dt = delta.get("type")
            if dt == "text_delta":
                return [self._chunk({"content": delta.get("text", "")})]
            if dt == "thinking_delta":
                text = delta.get("thinking", "")
                return [self._chunk({"reasoning": text, "reasoning_details": [
                    {"type": "reasoning.text", "index": idx, "format": FORMAT, "text": text}]})]
            if dt == "signature_delta":
                return [self._chunk({"reasoning_details": [{"type": "reasoning.text", "index": idx,
                                                            "format": FORMAT,
                                                            "signature": delta.get("signature", "")}]})]
            if dt == "input_json_delta":
                n = self._tool_index.get(idx, 0)
                return [self._chunk({"tool_calls": [{"index": n, "function": {
                    "arguments": delta.get("partial_json", "")}}]})]
            return []
        if kind == "message_delta":
            d = ev.get("delta") or {}
            if d.get("stop_reason"):
                self.finish_reason = _STOP.get(d["stop_reason"], "stop")
            self.stop_details = d.get("stop_details") or self.stop_details
            self._merge_usage(ev.get("usage"))
            return []
        return []

    def usage(self) -> dict:
        u = self._usage
        read = int(u.get("cache_read_input_tokens") or 0)
        write = int(u.get("cache_creation_input_tokens") or 0)
        split = u.get("cache_creation") or {}
        w1h = int(split.get("ephemeral_1h_input_tokens") or 0)
        w5m = int(split.get("ephemeral_5m_input_tokens") or 0) if split else write
        uncached = int(u.get("input_tokens") or 0)
        out = int(u.get("output_tokens") or 0)
        cost = cost_usd(self.price, uncached_input=uncached, cache_read=read, cache_write_5m=w5m,
                        cache_write_1h=w1h, output=out)
        prompt = uncached + read + write
        return {
            "prompt_tokens": prompt, "completion_tokens": out, "total_tokens": prompt + out,
            "prompt_tokens_details": {"cached_tokens": read, "cache_write_tokens": write},
            "completion_tokens_details": {"reasoning_tokens": 0},
            "cost": round(cost, 8), "is_byok": False,
            "cost_details": {"upstream_inference_cost": round(cost, 8)},
        }

    def finish(self) -> list[dict]:
        last = self._chunk({}, self.finish_reason or "stop")
        last["usage"] = self.usage()
        return [last]


def collect(chunks: list[dict]) -> dict:
    """Assemble streamed chunks into one non-streaming chat.completion object."""
    content, reasoning, details, tools = [], [], {}, {}
    finish, usage, head = "", None, {}
    for ch in chunks:
        head = head or ch
        usage = ch.get("usage") or usage
        for choice in ch.get("choices") or []:
            d = choice.get("delta") or {}
            if d.get("content"):
                content.append(d["content"])
            if d.get("reasoning"):
                reasoning.append(d["reasoning"])
            for det in d.get("reasoning_details") or []:
                block = details.setdefault((det.get("index"), det.get("type")),
                                           {k: v for k, v in det.items() if k not in ("text", "signature")})
                if det.get("text"):
                    block["text"] = block.get("text", "") + det["text"]
                if det.get("signature"):
                    block["signature"] = det["signature"]
            for tc in d.get("tool_calls") or []:
                entry = tools.setdefault(tc.get("index", 0), {"id": "", "type": "function",
                                                                "function": {"name": "", "arguments": ""}})
                entry["id"] = tc.get("id") or entry["id"]
                fn = tc.get("function") or {}
                entry["function"]["name"] = fn.get("name") or entry["function"]["name"]
                entry["function"]["arguments"] += fn.get("arguments") or ""
            finish = choice.get("finish_reason") or finish
    message: dict = {"role": "assistant", "content": "".join(content) or None}
    if reasoning:
        message["reasoning"] = "".join(reasoning)
    if details:
        message["reasoning_details"] = list(details.values())
    if tools:
        message["tool_calls"] = [tools[i] for i in sorted(tools)]
    return {"id": head.get("id"), "object": "chat.completion", "created": head.get("created"),
            "model": head.get("model"),
            "choices": [{"index": 0, "message": message, "finish_reason": finish or "stop"}],
            "usage": usage or {}}
