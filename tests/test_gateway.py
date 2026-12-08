import hashlib
import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

from ora_router import config as config_mod
from ora_router.server import build_server
from tests.fakes import FakeUpstream

TOKENS = {"pmo": "sk-ora-pmo", "legal": "sk-ora-legal", "marketing": "sk-ora-mkt", "admin": "sk-ora-admin"}


def sha(t):
    return hashlib.sha256(t.encode()).hexdigest()


CONFIG = """
[server]
port = 0
ledger = "{ledger}"

[providers.anthropic]
kind = "anthropic"
base_url = "{up}"
api_key_env = "ORA_TEST_ANTHROPIC_KEY"
max_data_class = "confidential"

[providers.mini]
kind = "openai"
base_url = "{up}/v1"
local = true
max_data_class = "privileged"

[providers.openrouter]
kind = "openai"
base_url = "{up}/v1"
max_data_class = "internal"

[keepwarm]
enabled = true
keys = ["pmo"]
timezone = "America/New_York"
hours = "08:00-19:00"
days = ["mon", "tue", "wed", "thu", "fri"]

[keys.pmo]
token_sha256 = "{pmo}"
tenant = "ops"
data_class = "confidential"
allow_models = ["anthropic/*", "mini/*"]

[keys.legal]
token_sha256 = "{legal}"
tenant = "law-firm"
data_class = "privileged"
allow_models = ["*"]

[keys.marketing]
token_sha256 = "{marketing}"
tenant = "marketing"
data_class = "internal"
allow_models = ["mini/*", "anthropic/claude-haiku-5-5"]
budget_usd_per_hour = 0.01
on_budget = "downgrade"
downgrade_to = "mini/qwen3:14b"

[keys.admin]
token_sha256 = "{admin}"
tenant = "ops"
admin = true

[[routes]]
name = "pmo-summarizer"
match = {{ key = "pmo", has_tools = false }}
to = "anthropic/claude-haiku-5.5"
effort = "low"
fallbacks = ["mini/qwen3:14b"]
"""


class GatewayTest(unittest.TestCase):
    def setUp(self):
        os.environ["ORA_TEST_ANTHROPIC_KEY"] = "sk-ant-test"
        self.up = FakeUpstream()
        self.tmp = tempfile.TemporaryDirectory()
        path = os.path.join(self.tmp.name, "config.toml")
        with open(path, "w") as f:
            f.write(CONFIG.format(up=self.up.url, ledger=os.path.join(self.tmp.name, "l.sqlite3"),
                                  **{k: sha(v) for k, v in TOKENS.items()}))
        self.srv = build_server(config_mod.load(path))
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}"
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.srv.gateway.ledger.close()
        self.up.close()
        self.tmp.cleanup()

    def call(self, key, body, path="/api/v1/chat/completions", method="POST"):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.url + path, data=data, method=method, headers={
            "Authorization": f"Bearer {TOKENS.get(key, key)}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    AGENT = {"model": "anthropic/claude-opus-5.5", "max_tokens": 8192,
             "messages": [{"role": "system", "content": "You are the PMO."}, {"role": "user", "content": "hi"}],
             "tools": [{"type": "function", "function": {"name": "list_events", "parameters": {"type": "object"}}}],
             "reasoning": {"enabled": True, "max_tokens": 4096}}

    def test_anthropic_round_trip_non_streaming(self):
        status, text = self.call("pmo", self.AGENT)
        self.assertEqual(status, 200, text)
        resp = json.loads(text)
        msg = resp["choices"][0]["message"]
        self.assertEqual(msg["content"], "Looking now.")
        self.assertEqual(msg["reasoning"], "Check the calendar.")
        self.assertEqual(msg["reasoning_details"][0]["signature"], "SIG123")
        self.assertEqual(msg["tool_calls"][0]["function"], {"name": "list_events", "arguments": '{"day": "today"}'})
        self.assertEqual(resp["choices"][0]["finish_reason"], "tool_calls")
        u = resp["usage"]
        self.assertEqual(u["prompt_tokens"], 62100)
        self.assertEqual(u["prompt_tokens_details"], {"cached_tokens": 60000, "cache_write_tokens": 2000})
        self.assertAlmostEqual(u["cost"], (100 * 4 + 60000 * 0.2 + 2000 * 5 + 500 * 20) / 1e6)
        sent = self.up.requests[0]
        self.assertTrue(sent["path"].startswith("/v1/messages"))
        self.assertEqual(sent["body"]["model"], "claude-opus-5-5")
        self.assertIn("sk-ant-test", " ".join(sent["headers"].values()))  # provider key from env
        self.assertEqual(sent["body"]["cache_control"], {"type": "ephemeral"})

    def test_streaming_emits_openai_chunks(self):
        status, text = self.call("pmo", dict(self.AGENT, stream=True))
        self.assertEqual(status, 200)
        lines = [l[6:] for l in text.splitlines() if l.startswith("data: ")]
        self.assertEqual(lines[-1], "[DONE]")
        chunks = [json.loads(l) for l in lines[:-1]]
        self.assertEqual(chunks[0]["choices"][0]["delta"]["role"], "assistant")
        self.assertEqual(chunks[-1]["choices"][0]["finish_reason"], "tool_calls")
        self.assertGreater(chunks[-1]["usage"]["cost"], 0)
        self.assertEqual(chunks[-1]["ora"]["provider"], "anthropic")

    def test_route_sends_tool_free_calls_to_the_cheap_model(self):
        body = {"model": "anthropic/claude-opus-5.5", "messages": [{"role": "user", "content": "summarize"}],
                "reasoning": {"effort": "minimal"}}
        status, text = self.call("pmo", body)
        self.assertEqual(status, 200, text)
        self.assertEqual(self.up.requests[0]["body"]["model"], "claude-haiku-5-5")
        self.assertEqual(self.up.requests[0]["body"]["output_config"], {"effort": "low"})
        self.assertEqual(json.loads(text)["ora"]["route"], "pmo-summarizer")

    def test_fallback_on_upstream_overload(self):
        self.up.fail_with = [(529, "overloaded")] * 3  # SDK retries twice, then the gateway falls back
        body = {"model": "anthropic/claude-opus-5.5", "messages": [{"role": "user", "content": "summarize"}]}
        status, text = self.call("pmo", body)
        self.assertEqual(status, 200, text)
        resp = json.loads(text)
        self.assertEqual(resp["choices"][0]["message"]["content"], "local reply")
        self.assertEqual(resp["ora"]["provider"], "mini")

    def test_local_provider_gets_a_clean_body(self):
        body = {"model": "mini/qwen3:14b", "cache_control": {"type": "ephemeral"}, "reasoning": {"enabled": True},
                "messages": [{"role": "system", "content": [{"type": "text", "text": "s",
                                                               "cache_control": {"type": "ephemeral"}}]},
                             {"role": "user", "content": "hi"}]}
        status, text = self.call("legal", body)
        self.assertEqual(status, 200, text)
        sent = self.up.requests[0]["body"]
        self.assertEqual(sent["model"], "qwen3:14b")
        self.assertNotIn("reasoning", sent)
        self.assertNotIn("cache_control", sent)
        self.assertEqual(sent["messages"][0]["content"], "s")
        self.assertEqual(json.loads(text)["usage"]["cost"], 0)

    def test_auth_and_policy(self):
        self.assertEqual(self.call("wrong-token", self.AGENT)[0], 401)
        # Model outside the key's allowlist.
        self.assertEqual(self.call("marketing", self.AGENT)[0], 403)
        # Privileged data may not leave for a provider cleared only to "confidential" ...
        status, text = self.call("legal", self.AGENT)
        self.assertEqual(status, 403)
        self.assertIn("privileged", text)
        # ... nor a confidential key for an aggregator cleared to "internal".
        status, _ = self.call("legal", dict(self.AGENT, model="openrouter/openai/gpt-x"))
        self.assertEqual(status, 403)
        self.assertEqual(self.up.requests, [])

    def test_budget_downgrade_and_usage_report(self):
        body = {"model": "anthropic/claude-haiku-5-5", "messages": [{"role": "user", "content": "x"}]}
        gw = self.srv.gateway
        gw.ledger.record(key="marketing", tenant="marketing", cost_usd=0.02)
        status, text = self.call("marketing", body)
        self.assertEqual(status, 200, text)
        self.assertEqual(json.loads(text)["ora"], {"route": "budget-downgrade", "provider": "mini", "cache_ttl": None})
        status, text = self.call("admin", None, path="/api/v1/usage?hours=1", method="GET")
        self.assertEqual(status, 200)
        self.assertIn("marketing", {r["key"] for r in json.loads(text)["data"]})
        status, text = self.call("marketing", None, path="/api/v1/usage", method="GET")
        self.assertEqual({r["key"] for r in json.loads(text)["data"]}, {"marketing"})

    STABLE = dict(AGENT, messages=[
        {"role": "system", "content": [
            {"type": "text", "text": "FIXED INSTRUCTIONS", "cache_control": {"type": "ephemeral", "ttl": "1h"}},
            {"type": "text", "text": "memory that changes"}]},
        {"role": "user", "content": "confidential question"}])

    def test_keepwarm_rereads_the_fixed_prefix_inside_working_hours(self):
        import datetime as dt
        import time
        from zoneinfo import ZoneInfo

        kw = self.srv.gateway.keepwarm
        self.assertEqual(self.call("pmo", self.STABLE)[0], 200)
        self.assertEqual(self.call("legal", {"model": "mini/qwen3:14b",
                                             "messages": [{"role": "user", "content": "x"}]})[0], 200)
        entry = kw._entries[("pmo", "claude-opus-5-5")]
        self.assertEqual(len(kw._entries), 1)  # only keys named in [keepwarm], only Anthropic calls
        tz = ZoneInfo("America/New_York")
        tuesday_10am = dt.datetime(2026, 12, 8, 10, 0, tzinfo=tz).timestamp()
        saturday = dt.datetime(2026, 12, 12, 10, 0, tzinfo=tz).timestamp()
        night = dt.datetime(2026, 12, 8, 23, 0, tzinfo=tz).timestamp()

        def idle(now, minutes):  # pretend the last use was `minutes` before `now`
            entry.last_real = entry.last_touch = now - minutes * 60
            entry.stopped = False

        idle(tuesday_10am, 10)
        self.assertEqual(kw.tick(tuesday_10am), 0)      # one-hour entry, used ten minutes ago: nothing to do
        idle(saturday, 52)
        self.assertEqual(kw.tick(saturday), 0)          # outside the configured days
        idle(night, 52)
        self.assertEqual(kw.tick(night), 0)             # outside the configured hours
        idle(tuesday_10am, 52)
        before = len(self.up.requests)
        self.assertEqual(kw.tick(tuesday_10am), 1)      # 52 of 60 minutes gone: refresh
        ping = self.up.requests[-1]["body"]
        self.assertEqual(len(self.up.requests), before + 1)
        self.assertEqual(ping["max_tokens"], 0)
        self.assertNotIn("stream", ping)
        self.assertNotIn("fallbacks", ping)
        self.assertEqual([b["text"] for b in ping["system"]], ["FIXED INSTRUCTIONS"])
        self.assertEqual(ping["messages"], [{"role": "user", "content": "."}])  # no conversation content
        self.assertEqual(ping["tools"][0]["name"], "list_events")
        self.assertEqual(ping["thinking"]["type"], "adaptive")
        self.assertEqual(kw.tick(tuesday_10am), 0)      # timer restarted
        rows = [r for r in self.srv.gateway.ledger.summary(key="pmo", hours=1)]
        self.assertAlmostEqual(sum(r["cost_usd"] for r in rows), 0.0324 + (3 * 4 + 50000 * 0.2) / 1e6, places=4)

        idle(tuesday_10am, 61)
        self.assertEqual(kw.tick(tuesday_10am), 0)      # already expired: do not pay for a write
        self.assertTrue(entry.stopped)

        idle(tuesday_10am, 52)
        self.up.ping_cache_read = 0
        self.assertEqual(kw.tick(tuesday_10am), 1)
        self.assertTrue(entry.stopped)                  # found nothing cached: pause until the next real call

        idle(tuesday_10am, 52)
        entry.last_real = tuesday_10am - 4 * 3600
        self.assertEqual(kw.tick(tuesday_10am), 0)      # unused for hours: let it go cold
        self.assertEqual(kw._entries, {})

    def test_thinking_rejection_recovers(self):
        self.up.fail_with = [(400, "messages.1.content.0: Invalid `signature` in `thinking` block.")]
        body = dict(self.AGENT)
        body["messages"] = body["messages"] + [
            {"role": "assistant", "content": "a",
             "reasoning_details": [{"type": "reasoning.text", "text": "t", "signature": "OLD"}]},
            {"role": "user", "content": "again"}]
        status, text = self.call("pmo", body)
        self.assertEqual(status, 200, text)
        retry = self.up.requests[1]["body"]
        self.assertNotIn("thinking", [b["type"] for m in retry["messages"] for b in m["content"]])


if __name__ == "__main__":
    unittest.main()
