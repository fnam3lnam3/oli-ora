import unittest

from ora_router.pricing import DEFAULT_PRICES, cost_usd
from ora_router.server import CacheClock
from ora_router.translate import BadRequest, effort_from_reasoning, strip_thinking, to_anthropic

TOOLS = [{"type": "function", "function": {"name": "list_events", "description": "List events",
                                           "parameters": {"type": "object", "properties": {}}}}]


def body(**over):
    base = {
        "model": "anthropic/claude-opus-5.5", "max_tokens": 8192,
        "messages": [
            {"role": "system", "content": [
                {"type": "text", "text": "STABLE", "cache_control": {"type": "ephemeral", "ttl": "1h"}},
                {"type": "text", "text": "memory"}]},
            {"role": "user", "content": "hello"},
            {"role": "assistant", "content": "ok", "reasoning": "plain trace text",
             "reasoning_details": [{"type": "reasoning.text", "index": 0, "text": "t", "signature": "S"}],
             "tool_calls": [{"id": "call_1", "type": "function",
                             "function": {"name": "list_events", "arguments": "{\"day\": \"today\"}"}}]},
            {"role": "tool", "tool_call_id": "call_1", "content": "[]"},
            {"role": "user", "content": "thanks"},
        ],
        "tools": TOOLS, "tool_choice": "auto",
        "reasoning": {"enabled": True, "summary": "auto", "max_tokens": 4096},
        "cache_control": {"type": "ephemeral"},
    }
    base.update(over)
    return base


class RequestTranslation(unittest.TestCase):
    def test_messages_tools_and_system(self):
        p, betas = to_anthropic(body(), "claude-opus-5-5", binding="drop_block", refusal_fallback=True)
        self.assertEqual(p["system"][0]["cache_control"], {"type": "ephemeral", "ttl": "1h"})
        self.assertEqual([m["role"] for m in p["messages"]], ["user", "assistant", "user"])
        assistant = p["messages"][1]["content"]
        self.assertEqual([b["type"] for b in assistant], ["thinking", "text", "tool_use"])
        self.assertEqual(assistant[0]["signature"], "S")
        self.assertEqual(assistant[2]["input"], {"day": "today"})
        # The tool result and the following user text merge into one user turn.
        self.assertEqual([b["type"] for b in p["messages"][2]["content"]], ["tool_result", "text"])
        self.assertEqual(p["tools"][0]["input_schema"], {"type": "object", "properties": {}})
        self.assertEqual(p["cache_control"], {"type": "ephemeral"})
        self.assertEqual(p["thinking"]["type"], "adaptive")
        self.assertEqual(p["thinking"]["block_binding"], {"prefix_mismatch_behavior": "drop_block"})
        self.assertEqual(p["output_config"], {"effort": "medium"})  # 4096 / 8192
        self.assertEqual(p["fallbacks"], "default")
        self.assertIn("thinking-binding-controls-2026-08-01", betas)
        self.assertIn("server-side-fallback-2026-07-01", betas)
        self.assertNotIn("budget_tokens", p["thinking"])

    def test_forced_tool_choice_becomes_a_prompt_note_on_models_that_reject_it(self):
        p, _ = to_anthropic(body(tool_choice="required"), "claude-opus-5-5")
        self.assertNotIn("tool_choice", p)
        self.assertIn("at least one", p["system"][-1]["text"])
        p, _ = to_anthropic(body(tool_choice="required"), "claude-opus-4-8")
        self.assertEqual(p["tool_choice"], {"type": "any"})

    def test_one_hour_ttl_upgrades_every_marker(self):
        b = body()
        b["messages"][0]["content"][0]["cache_control"] = {"type": "ephemeral"}
        p, _ = to_anthropic(b, "claude-opus-5-5", cache_ttl="1h")
        self.assertEqual(p["system"][0]["cache_control"]["ttl"], "1h")
        self.assertEqual(p["cache_control"]["ttl"], "1h")

    def test_effort_none(self):
        p, _ = to_anthropic(body(reasoning={"effort": "none"}), "claude-opus-5-5")
        self.assertEqual(p["output_config"], {"effort": "low"})  # thinking cannot be disabled
        p, _ = to_anthropic(body(reasoning={"effort": "none"}), "claude-opus-4-8")
        self.assertEqual(p["thinking"], {"type": "disabled"})

    def test_legacy_model_uses_budget_tokens(self):
        p, _ = to_anthropic(body(), "claude-haiku-4-5")
        self.assertEqual(p["thinking"], {"type": "enabled", "budget_tokens": 4096})

    def test_route_effort_overrides_request(self):
        p, _ = to_anthropic(body(), "claude-sonnet-5-5", effort="low")
        self.assertEqual(p["output_config"], {"effort": "low"})

    def test_effort_mapping(self):
        self.assertEqual(effort_from_reasoning({"effort": "minimal"}, 8192), "low")
        self.assertEqual(effort_from_reasoning({"max_tokens": 7782}, 8192), "xhigh")
        self.assertIsNone(effort_from_reasoning(None, 8192))

    def test_strip_thinking(self):
        p, _ = to_anthropic(body(), "claude-opus-5-5", binding="drop_block")
        s = strip_thinking(p)
        self.assertNotIn("thinking", [b["type"] for m in s["messages"] for b in m["content"]])
        self.assertNotIn("block_binding", s["thinking"])

    def test_rejects_bad_input(self):
        with self.assertRaises(BadRequest):
            to_anthropic({"messages": []}, "claude-opus-5-5")
        with self.assertRaises(BadRequest):
            to_anthropic({"messages": [{"role": "robot", "content": "x"}]}, "claude-opus-5-5")


class Money(unittest.TestCase):
    def test_cost_formula(self):
        price = DEFAULT_PRICES["claude-opus-5-5"]
        got = cost_usd(price, uncached_input=100, cache_read=60000, cache_write_5m=2000, cache_write_1h=0,
                       output=500)
        self.assertAlmostEqual(got, (100 * 4 + 60000 * 0.2 + 2000 * 5 + 500 * 20) / 1e6)


class Clock(unittest.TestCase):
    def test_polling_mode(self):
        c = CacheClock()
        self.assertEqual(c.ttl("a", now=0)[0], "5m")
        self.assertEqual(c.ttl("a", now=30)[0], "5m")       # tight loop: default cache stays warm
        self.assertEqual(c.ttl("a", now=30 + 900)[0], "1h")  # woke 15 minutes later: polling
        self.assertEqual(c.ttl("a", now=30 + 910)[0], "1h")  # sticky within the burst
        self.assertEqual(c.ttl("a", now=30 + 910 + 7200)[0], "5m")  # idle past an hour: reset


if __name__ == "__main__":
    unittest.main()
