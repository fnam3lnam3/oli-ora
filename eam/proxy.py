"""OpenAI-compatible, budget-enforcing proxy.

Point any OpenAI-compatible client at this proxy (for Headlong:
``LLM_PROVIDER=openai-compatible`` and ``LLM_API_URL=http://127.0.0.1:8787/a/<agent>/v1``).
Each request is routed by the Governor, the model is rewritten to the chosen
tier, ``max_tokens`` is clamped to fit the ceiling, the call is forwarded
upstream (default OpenRouter), and actual cost is recorded.

Optional request headers refine routing:
    X-EAM-Task-Class   e.g. legal, draft, triage, heartbeat
    X-EAM-Risk         normal | high
    X-EAM-Recipient    principal | assurance (protected channel)

If the client asks for ``stream: true`` the proxy calls upstream without
streaming and replays the result as a single server-sent-events chunk, which
keeps budget accounting exact at the cost of time-to-first-token.

Stdlib only. Run: ``python -m eam.proxy --config governor.yaml``.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from eam.governor import Governor

PATH_RE = re.compile(r"^/a/(?P<agent>[\w.-]+)(?P<rest>/v1/.*)$")


def estimate_tokens(messages) -> int:
    return max(1, len(json.dumps(messages)) // 4)


def make_handler(gov: Governor, upstream: str, api_key: str | None, default_class: dict[str, str]):
    class Handler(BaseHTTPRequestHandler):
        server_version = "eam-proxy/1.0"

        def log_message(self, fmt, *args):  # quiet by default
            if os.environ.get("EAM_PROXY_VERBOSE"):
                super().log_message(fmt, *args)

        def _json(self, code: int, obj: dict) -> None:
            body = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path in ("/status", "/healthz"):
                return self._json(200, gov.status())
            return self._json(404, {"error": {"message": "not found"}})

        def do_POST(self):
            m = PATH_RE.match(self.path)
            if not m or not m["rest"].endswith("/chat/completions"):
                return self._json(404, {"error": {"message": "use /a/<agent>/v1/chat/completions"}})
            agent = m["agent"]
            try:
                req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            except (ValueError, json.JSONDecodeError):
                return self._json(400, {"error": {"message": "invalid JSON"}})
            want_stream = bool(req.get("stream"))
            est_in = estimate_tokens(req.get("messages", []))
            est_out = int(req.get("max_tokens") or req.get("max_completion_tokens") or 1024)
            d = gov.decide(
                agent,
                task_class=self.headers.get("X-EAM-Task-Class") or default_class.get(agent, "general"),
                risk=self.headers.get("X-EAM-Risk", "normal"),
                est_input_tokens=est_in,
                est_output_tokens=est_out,
                recipient_role=self.headers.get("X-EAM-Recipient"),
            )
            if not d.allowed:
                return self._json(
                    429,
                    {"error": {"type": "eam_budget", "message": d.reason,
                               "retry_after_s": d.min_think_interval_s}},
                )
            req["model"] = d.model
            req["stream"] = False
            req.pop("stream_options", None)
            if d.max_output_tokens is not None:
                req["max_tokens"] = min(est_out, d.max_output_tokens)
                req.pop("max_completion_tokens", None)
            req.setdefault("usage", {"include": True})  # OpenRouter returns cost
            headers = {"Content-Type": "application/json"}
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"
            up = urllib.request.Request(
                upstream.rstrip("/") + "/chat/completions",
                data=json.dumps(req).encode(), headers=headers, method="POST",
            )
            try:
                with urllib.request.urlopen(up, timeout=600) as r:
                    resp = json.loads(r.read())
            except urllib.error.HTTPError as e:
                return self._json(e.code, {"error": {"message": e.read().decode()[:2000]}})
            except urllib.error.URLError as e:
                return self._json(502, {"error": {"message": f"upstream: {e.reason}"}})
            usage = resp.get("usage") or {}
            cost = usage.get("cost")
            if cost is None:
                cost = gov.price(d.tier, int(usage.get("prompt_tokens", est_in)),
                                 int(usage.get("completion_tokens", 0)))
            gov.record(agent, float(cost), {
                "tier": d.tier, "model": d.model, "downgraded": d.downgraded,
                "input_tokens": usage.get("prompt_tokens"),
                "output_tokens": usage.get("completion_tokens"),
            })
            resp.setdefault("eam", {}).update(
                {"tier": d.tier, "downgraded": d.downgraded, "reason": d.reason,
                 "cost_usd": cost, "min_think_interval_s": d.min_think_interval_s}
            )
            if not want_stream:
                return self._json(200, resp)
            self._sse(resp)

        def _sse(self, resp: dict) -> None:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            choice = (resp.get("choices") or [{}])[0]
            msg = choice.get("message") or {}
            delta = {"role": "assistant", "content": msg.get("content")}
            if msg.get("tool_calls"):
                delta["tool_calls"] = [dict(tc, index=i) for i, tc in enumerate(msg["tool_calls"])]
            chunk = {
                "id": resp.get("id"), "object": "chat.completion.chunk",
                "model": resp.get("model"),
                "choices": [{"index": 0, "delta": delta,
                             "finish_reason": choice.get("finish_reason")}],
                "usage": resp.get("usage"),
            }
            self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
            self.wfile.write(b"data: [DONE]\n\n")

    return Handler


def serve(gov: Governor, host: str, port: int, upstream: str, api_key: str | None,
          default_class: dict[str, str] | None = None) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), make_handler(gov, upstream, api_key, default_class or {}))


def main() -> None:
    ap = argparse.ArgumentParser(description="EAM budget-enforcing OpenAI-compatible proxy")
    ap.add_argument("--config", required=True, help="governor YAML")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8787)
    ap.add_argument("--upstream", default=os.environ.get("EAM_UPSTREAM", "https://openrouter.ai/api/v1"))
    args = ap.parse_args()
    gov = Governor.from_file(args.config)
    srv = serve(gov, args.host, args.port, args.upstream, os.environ.get("EAM_UPSTREAM_API_KEY"),
                gov.default_task_class)
    print(f"eam-proxy on http://{args.host}:{args.port}  upstream={args.upstream}")
    srv.serve_forever()


if __name__ == "__main__":
    main()
