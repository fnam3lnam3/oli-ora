"""Fake upstreams: a minimal Anthropic Messages endpoint and an OpenAI-compatible one."""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def _sse(handler, events):
    handler.send_response(200)
    handler.send_header("Content-Type", "text/event-stream")
    handler.end_headers()
    for name, data in events:
        line = (f"event: {name}\n" if name else "") + f"data: {data if isinstance(data, str) else json.dumps(data)}\n\n"
        handler.wfile.write(line.encode())
    handler.wfile.flush()


def anthropic_events(model: str, *, tool: bool = True) -> list:
    usage = {"input_tokens": 100, "output_tokens": 1, "cache_read_input_tokens": 60000,
             "cache_creation_input_tokens": 2000,
             "cache_creation": {"ephemeral_5m_input_tokens": 2000, "ephemeral_1h_input_tokens": 0}}
    ev = [
        ("message_start", {"type": "message_start", "message": {
            "id": "msg_1", "type": "message", "role": "assistant", "model": model, "content": [],
            "stop_reason": None, "stop_sequence": None, "usage": usage}}),
        ("content_block_start", {"type": "content_block_start", "index": 0,
                                 "content_block": {"type": "thinking", "thinking": "", "signature": ""}}),
        ("content_block_delta", {"type": "content_block_delta", "index": 0,
                                 "delta": {"type": "thinking_delta", "thinking": "Check the calendar."}}),
        ("content_block_delta", {"type": "content_block_delta", "index": 0,
                                 "delta": {"type": "signature_delta", "signature": "SIG123"}}),
        ("content_block_stop", {"type": "content_block_stop", "index": 0}),
        ("content_block_start", {"type": "content_block_start", "index": 1,
                                 "content_block": {"type": "text", "text": ""}}),
        ("content_block_delta", {"type": "content_block_delta", "index": 1,
                                 "delta": {"type": "text_delta", "text": "Looking now."}}),
        ("content_block_stop", {"type": "content_block_stop", "index": 1}),
    ]
    if tool:
        ev += [
            ("content_block_start", {"type": "content_block_start", "index": 2, "content_block": {
                "type": "tool_use", "id": "toolu_1", "name": "list_events", "input": {}}}),
            ("content_block_delta", {"type": "content_block_delta", "index": 2,
                                     "delta": {"type": "input_json_delta", "partial_json": '{"day": '}}),
            ("content_block_delta", {"type": "content_block_delta", "index": 2,
                                     "delta": {"type": "input_json_delta", "partial_json": '"today"}'}}),
            ("content_block_stop", {"type": "content_block_stop", "index": 2}),
        ]
    ev += [
        ("message_delta", {"type": "message_delta",
                           "delta": {"stop_reason": "tool_use" if tool else "end_turn", "stop_sequence": None},
                           "usage": {"output_tokens": 500}}),
        ("message_stop", {"type": "message_stop"}),
    ]
    return ev


class FakeUpstream:
    """Serves both API shapes and records every request it receives."""

    def __init__(self):
        self.requests: list[dict] = []
        self.fail_with: list[tuple[int, str]] = []  # queued (status, message) failures
        self.ping_cache_read = 50000
        outer = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                outer.requests.append({"path": self.path, "body": body, "headers": dict(self.headers)})
                if outer.fail_with:
                    status, message = outer.fail_with.pop(0)
                    data = json.dumps({"type": "error", "error": {"type": "api_error", "message": message}}).encode()
                    self.send_response(status)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                    return
                if self.path.startswith("/v1/messages") and not body.get("stream"):
                    data = json.dumps({
                        "id": "msg_ping", "type": "message", "role": "assistant", "model": body["model"],
                        "content": [], "stop_reason": "max_tokens", "stop_sequence": None,
                        "usage": {"input_tokens": 3, "output_tokens": 0,
                                  "cache_read_input_tokens": outer.ping_cache_read,
                                  "cache_creation_input_tokens": 0}}).encode()
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                    return
                if self.path.startswith("/v1/messages"):
                    return _sse(self, anthropic_events(body["model"], tool=bool(body.get("tools"))))
                chunk = {"id": "c1", "model": body["model"], "choices": [
                    {"index": 0, "delta": {"role": "assistant", "content": "local reply"}, "finish_reason": None}]}
                end = {"id": "c1", "model": body["model"],
                       "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
                       "usage": {"prompt_tokens": 40, "completion_tokens": 5, "total_tokens": 45}}
                _sse(self, [(None, chunk), (None, end), (None, "[DONE]")])

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
