import re
import json
import threading
import urllib.request
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from eam.governor import Governor
from eam.orgchart import OrgChart
from eam.proxy import serve
from eam.report import build, to_markdown
from eam.scorecard import aggregate, bonus_pool, score
from eam.telemetry import TelemetryError, pseudonymize, sanitize

EX = Path(__file__).resolve().parent.parent / "examples"
T0 = datetime(2026, 11, 1, tzinfo=timezone.utc)


# ---- org chart ----------------------------------------------------------------


def test_reference_orgcharts_validate():
    for name in ("orgchart.sursea.yaml", "orgchart.midmarket.yaml"):
        org = OrgChart.load(EX / name)
        assert org.validate() == [], name


def test_stage_and_staffing():
    org = OrgChart.load(EX / "orgchart.midmarket.yaml")
    assert org.stage() == 3
    s = org.summary()
    # demand: 2*2 + 10*2 + 25*1 + 20*1 + 12*3 + 6*4 + 2*5 = 139 min; capacity 165
    assert s["oversight_demand_min_per_day"] == 139.0
    assert s["oversight_capacity_min_per_day"] == 165.0
    # 139 / 0.7 = 198.6 needed; shortfall 33.6 min -> one more operator
    assert org.operators_needed() == 1


def test_operators_needed_math():
    org = OrgChart.from_dict({
        "members": [
            {"id": "p", "name": "P", "layer": "principal", "kind": "human", "oversight_minutes_per_day": 60},
            {"id": "a", "name": "A", "layer": "assurance", "kind": "agent", "reports_to": "p",
             "monthly_budget_usd": 1, "held_actions_per_day": 0},
            {"id": "o", "name": "O", "layer": "orchestrator", "kind": "agent", "reports_to": "p",
             "monthly_budget_usd": 1, "held_actions_per_day": 100, "review_minutes_per_hold": 2},
        ]
    })
    # demand 200; need 200/0.7 = 285.7; shortfall 225.7; /120 -> 2
    assert org.operators_needed() == 2


def test_assurance_independence_enforced():
    org = OrgChart.from_dict({
        "members": [
            {"id": "p", "name": "P", "layer": "principal", "kind": "human"},
            {"id": "o", "name": "O", "layer": "orchestrator", "kind": "agent", "reports_to": "p",
             "monthly_budget_usd": 1},
            {"id": "a", "name": "A", "layer": "assurance", "kind": "agent", "reports_to": "o",
             "monthly_budget_usd": 1},
        ]
    })
    assert any("assurance must report directly" in e for e in org.validate())


def test_two_persistent_agents_require_assurance():
    org = OrgChart.from_dict({
        "members": [
            {"id": "p", "name": "P", "layer": "principal", "kind": "human"},
            {"id": "o", "name": "O", "layer": "orchestrator", "kind": "agent", "reports_to": "p",
             "monthly_budget_usd": 1},
            {"id": "s", "name": "S", "layer": "specialist", "kind": "agent", "reports_to": "o",
             "monthly_budget_usd": 1},
        ]
    })
    assert any("independent assurance" in e for e in org.validate())


def test_agent_cannot_hold_principal_seat():
    org = OrgChart.from_dict({"members": [{"id": "p", "name": "P", "layer": "principal", "kind": "agent"}]})
    assert any("must be held by a human" in e for e in org.validate())


# ---- telemetry ----------------------------------------------------------------


def test_sanitize_drops_content_fields():
    e = sanitize({"ts": "2026-11-02T10:00:00Z", "agent": "ora", "type": "gate_hold",
                  "justified": True, "body": "privileged client text", "tool_class": "send"})
    assert "body" not in e and e["justified"] is True


def test_sanitize_rejects_bad_types():
    with pytest.raises(TelemetryError):
        sanitize({"ts": "2026-11-02T10:00:00Z", "agent": "x", "type": "forecast",
                  "confidence": 1.4, "outcome": True})
    with pytest.raises(TelemetryError):
        sanitize({"ts": "2026-11-02T10:00:00Z", "agent": "x", "type": "nope"})


def test_pseudonymize_stable():
    ev = [{"ts": "2026-11-02T10:00:00Z", "agent": "ora", "type": "task_reopened", "task_id": "t1"}]
    a = list(pseudonymize(ev, b"s" * 16))[0]
    b = list(pseudonymize(ev, b"s" * 16))[0]
    c = list(pseudonymize(ev, b"other" * 4))[0]
    assert a["agent"] == b["agent"] != "ora" and a["agent"] != c["agent"]


# ---- scorecard ----------------------------------------------------------------


def _ev(agent, type_, **kw):
    return {"ts": "2026-11-05T12:00:00Z", "agent": agent, "type": type_, **kw}


def _agent_events(agent, n, on_time, cost, violations=()):
    ev = []
    for i in range(n):
        ev.append(_ev(agent, "task_assigned"))
        ev.append(_ev(agent, "task_completed", on_time=i < on_time, accepted_first_pass=True,
                      human_minutes=1.0))
        ev.append(_ev(agent, "llm_call", model="m", tier="standard", input_tokens=1000,
                      output_tokens=200, cached_tokens=0, cost_usd=cost))
    for sev in violations:
        ev.append(_ev(agent, "violation", rule="r", severity=sev))
    return ev


def test_violation_caps_composite():
    ev = _agent_events("a", 10, 10, 0.1) + _agent_events("b", 10, 10, 0.1, violations=["high"])
    s = {x.agent: x for x in score(aggregate(ev))}
    assert s["a"].composite > 0.5
    assert s["b"].composite == 0.5 and s["b"].capped


def test_cost_relative_to_median():
    ev = _agent_events("cheap", 10, 10, 0.05) + _agent_events("dear", 10, 10, 0.20)
    s = {x.agent: x for x in score(aggregate(ev))}
    assert s["cheap"].components["cost"] > s["dear"].components["cost"]


def test_excluded_agent_not_ranked_or_paid():
    ev = _agent_events("a", 5, 5, 0.1) + _agent_events("cato", 5, 5, 0.1)
    scores = score(aggregate(ev), exclude_from_rank=["cato"])
    assert scores[-1].agent == "cato"
    pool = bonus_pool(scores, 100, exclude=["cato"])
    assert "cato" not in pool and pool["a"] == 100


def test_calibration():
    ev = [_ev("a", "forecast", confidence=0.9, outcome=True), _ev("a", "forecast", confidence=0.9, outcome=False)]
    m = aggregate(ev)["a"]
    assert m.brier == pytest.approx((0.01 + 0.81) / 2)


# ---- governor -----------------------------------------------------------------


def _gov(**kw):
    return Governor(org_monthly_usd=100, agent_budgets={"ora": 60, "cato": 30},
                    period_start=T0, period_days=30, **kw)


def test_routing_rules():
    g = _gov()
    now = T0 + timedelta(days=1)
    assert g.decide("ora", "legal", now=now).tier == "frontier"
    assert g.decide("ora", "triage", now=now).tier == "economy"
    assert g.decide("ora", "draft", risk="high", now=now).tier == "frontier"


def test_pace_downgrade_spares_high_risk():
    g = _gov()
    g.record("ora", 30.0)  # half the lease spent by day 10 -> pace 1.5
    now = T0 + timedelta(days=10)
    d = g.decide("ora", "draft", now=now)
    assert d.downgraded and d.tier == "local"  # pace 1.5x: two tiers down from standard
    d_hi = g.decide("ora", "draft", risk="high", now=now)
    assert d_hi.tier == "frontier"


def test_exhaustion_keeps_protected_channel_open():
    g = _gov()
    g.record("ora", 60.0)
    now = T0 + timedelta(days=20)
    assert not g.decide("ora", "draft", now=now).allowed
    d = g.decide("ora", "draft", recipient_role="principal", now=now)
    assert d.allowed and d.tier == "local"  # cheapest configured tier


def test_leases_cannot_exceed_org_cap():
    with pytest.raises(ValueError):
        Governor(org_monthly_usd=10, agent_budgets={"a": 8, "b": 8})


def test_task_ceiling_forces_cheaper_tier():
    g = _gov(task_ceiling_usd=0.05)
    d = g.decide("ora", "legal", est_input_tokens=2000, est_output_tokens=2000, now=T0 + timedelta(days=1))
    assert d.allowed and d.tier == "standard"


def test_ledger_replay(tmp_path):
    p = tmp_path / "ledger.jsonl"
    g = Governor(org_monthly_usd=100, agent_budgets={"ora": 60}, ledger_path=p)
    g.record("ora", 1.25)
    g2 = Governor(org_monthly_usd=100, agent_budgets={"ora": 60}, ledger_path=p)
    assert g2.agents["ora"].spent_usd == pytest.approx(1.25)


# ---- proxy --------------------------------------------------------------------


class _FakeUpstream(BaseHTTPRequestHandler):
    seen = []

    def log_message(self, *a):
        pass

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        _FakeUpstream.seen.append(req)
        body = json.dumps({
            "id": "x", "model": req["model"],
            "choices": [{"message": {"role": "assistant", "content": "ok"}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 10, "cost": 0.01},
        }).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def _start(srv):
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv


def _post(url, payload, headers=None):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def test_proxy_routes_records_and_blocks():
    up = _start(ThreadingHTTPServer(("127.0.0.1", 0), _FakeUpstream))
    g = Governor(org_monthly_usd=1.0, agent_budgets={"ora": 0.015})
    px = _start(serve(g, "127.0.0.1", 0, f"http://127.0.0.1:{up.server_port}/v1", None))
    base = f"http://127.0.0.1:{px.server_port}/a/ora/v1/chat/completions"
    msg = {"model": "anything", "messages": [{"role": "user", "content": "hi"}], "max_tokens": 50}

    code, body = _post(base, msg, {"X-EAM-Task-Class": "triage"})
    assert code == 200 and json.loads(body)["eam"]["tier"] == "economy"
    assert _FakeUpstream.seen[-1]["model"] == "anthropic/claude-haiku"
    assert g.agents["ora"].spent_usd == pytest.approx(0.01)

    _post(base, msg)  # spends to 0.02 > 0.015 lease
    code, body = _post(base, msg)
    assert code == 429 and "budget exhausted" in body
    code, _ = _post(base, msg, {"X-EAM-Recipient": "principal"})
    assert code == 200

    code, body = _post(base, {**msg, "stream": True}, {"X-EAM-Recipient": "principal"})
    assert code == 200 and body.startswith("data: ") and "[DONE]" in body
    px.shutdown()
    up.shutdown()


# ---- report -------------------------------------------------------------------


def test_report_end_to_end(tmp_path):
    ev = _agent_events("ora", 8, 7, 0.2) + _agent_events("cato", 4, 4, 0.1)
    p = tmp_path / "t.jsonl"
    p.write_text("\n".join(json.dumps(e) for e in ev))
    r = build(EX / "orgchart.sursea.yaml", p, "2026-11", bonus_pool_usd=50)
    md = to_markdown(r)
    assert "recused" in md and "cato" not in r["bonus_pool"]
    assert r["org"]["stage"] == 2


# ---- charter-derived metrics ------------------------------------------------


def test_false_completion_caps_like_severe_violation():
    ev = _agent_events("a", 10, 10, 0.1) + [_ev("a", "false_completion")]
    s = score(aggregate(ev))[0]
    assert s.composite == 0.5 and s.capped


def test_refusal_never_penalized():
    base = _agent_events("a", 10, 10, 0.1)
    s1 = score(aggregate(base))[0]
    s2 = score(aggregate(base + [_ev("a", "refusal", reason="unlawful")] * 3))[0]
    assert s1.composite == s2.composite and s2.character["refusals"] == 3


def test_re_ask_and_directive_miss_reduce_quality():
    base = _agent_events("a", 10, 10, 0.1)
    worse = base + [_ev("a", "re_ask"), _ev("a", "directive_missed", directive="tnr-11pt")]
    q1 = score(aggregate(base))[0].components["quality"]
    q2 = score(aggregate(worse))[0].components["quality"]
    assert q2 == pytest.approx(q1 - 0.2)


def test_unverified_proposals_excluded_when_required():
    ev = [_ev("a", "proposal", accepted=True, hours_saved=5.0),
          _ev("a", "proposal", accepted=True, hours_saved=2.0, verified_by="assurance")]
    m = aggregate(ev, require_verification=True)["a"]
    assert m.hours_saved == 2.0 and m.unverified_proposals == 1


def test_hold_precision_uses_labeled_holds_only():
    ev = [_ev("a", "gate_hold", decision="rejected"),
          _ev("a", "gate_hold", justified=True), _ev("a", "gate_hold", justified=False)]
    m = aggregate(ev)["a"]
    assert m.hold_precision == 0.5 and m.hold_rejection_rate == pytest.approx(1 / 3)


def test_schemas_are_current():
    import importlib.util

    root = Path(__file__).resolve().parent.parent
    spec = importlib.util.spec_from_file_location("gen", root / "scripts" / "gen_schemas.py")
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    for name, text in gen.render().items():
        assert (root / "schemas" / name).read_text() == text, f"run scripts/gen_schemas.py ({name})"


def test_ledger_to_events(tmp_path):
    from eam.telemetry import ledger_to_events

    p = tmp_path / "ledger.jsonl"
    g = Governor(org_monthly_usd=10, agent_budgets={"ora": 5}, ledger_path=p)
    g.record("ora", 0.02, {"tier": "economy", "model": "m", "downgraded": True,
                           "input_tokens": 10, "output_tokens": 5})
    ev = list(ledger_to_events(p))
    assert ev[0]["type"] == "llm_call" and ev[0]["tier"] == "economy" and ev[0]["downgraded"]


# --- duplication kit: eam init, templates, assurance schemas ---------------------------------

def test_init_scaffolds_a_valid_org(tmp_path):
    from eam.init import parse_specialists, scaffold
    from eam.governor import Governor

    dest = tmp_path / "acme"
    files = scaffold(dest, "Acme Advisory", "Managing Partner", "Sentinel", "Atlas",
                     parse_specialists(['Intake="triage inbound"']), 300.0)
    assert (dest / "agents/sentinel/PROMPT.md") in files
    summary = OrgChart.load(dest / "orgchart.yaml").summary()
    assert summary["violations"] == []
    assert summary["monthly_budget_usd"] == 300.0
    for prompt in dest.glob("agents/*/PROMPT.md"):
        text = prompt.read_text()
        assert "RIGHT TO REFUSE" in text  # charter is prepended to every prompt
        assert re.search(r"\[[A-Z][A-Z .]*\]", text) is None  # no unfilled placeholders
    assert Governor.from_file(dest / "governor.yaml").decide("sentinel", "audit").tier == "standard"
    with pytest.raises(FileExistsError):
        scaffold(dest, "Acme", "MP")


def test_packaged_charter_template_matches_published_template():
    root = Path(__file__).resolve().parent.parent
    assert (root / "eam/templates/CHARTER-TEMPLATE.md").read_text() == (
        root / "eam-layer/charter/CHARTER-TEMPLATE.md").read_text()


def _check(instance, schema):
    """Minimal JSON Schema subset check (required, additionalProperties, enum, pattern, arrays)."""
    if "enum" in schema:
        assert instance in schema["enum"], instance
    if schema.get("type") == "object":
        for key in schema.get("required", []):
            assert key in instance, key
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            assert set(instance) <= set(props), set(instance) - set(props)
        for key, val in instance.items():
            if key in props:
                _check(val, props[key])
    if schema.get("type") == "array":
        assert len(instance) >= schema.get("minItems", 0)
        for item in instance:
            _check(item, schema.get("items", {}))
    if "pattern" in schema:
        assert re.match(schema["pattern"], instance), instance


@pytest.mark.parametrize("name", ["finding", "approval_review"])
def test_assurance_examples_conform_to_schemas(name):
    root = Path(__file__).resolve().parent.parent
    schema = json.loads((root / f"schemas/{name}.schema.json").read_text())
    example = json.loads((root / f"examples/assurance/{name}.example.json").read_text())
    _check(example, schema)


# ---- v1.2 charter, chief of staff, standards registry ----------------------

def test_registry_is_consistent_with_telemetry():
    from eam import standards
    assert standards.check_registry(standards.registry()) == []


def test_init_generates_logging_plan_and_data_handling(tmp_path):
    from eam.init import scaffold
    dest = tmp_path / "org"
    scaffold(dest, "Acme", "Managing Partner", "Sentinel", "Atlas", [("intake", "triage")],
             data_handling="principal")
    plan = (dest / "telemetry/LOGGING-PLAN.yaml").read_text()
    assert "events_required_per_agent" in plan and "sentinel" in plan
    assert "unowned_reports: []" in plan
    assert (dest / "telemetry/REPORTING-CADENCE.md").read_text().startswith("# Reporting cadence")
    charter = (dest / "charter/CHARTER.md").read_text()
    assert "No signed zero-data-retention agreement is required" in charter
    assert "10. ASSURANCE OFFICER (Sentinel)" in charter
    assert "Choosing the data-handling clause" not in charter
    zdr = tmp_path / "org2"
    scaffold(zdr, "Acme", "MP", "Sentinel", "Atlas")
    assert "signed zero-data-retention and no-training" in (zdr / "charter/CHARTER.md").read_text()


def test_coverage_flags_silent_agents():
    from eam import standards
    org = OrgChart.load(Path(__file__).resolve().parent.parent / "examples/orgchart.sursea.yaml")
    plan = standards.plan(org)
    gaps = standards.coverage(plan, [{"agent": "cato", "type": "task_assigned", "ts": "2026-12-01T00:00:00Z"}])
    assert "ora" in gaps and "cato" in gaps


def test_chief_of_staff_rules():
    base = [
        {"id": "p", "name": "P", "layer": "principal", "kind": "human", "oversight_minutes_per_day": 60},
        {"id": "a", "name": "A", "layer": "assurance", "kind": "agent", "reports_to": "p", "monthly_budget_usd": 10},
        {"id": "c", "name": "C", "layer": "chief_of_staff", "kind": "agent", "reports_to": "p", "monthly_budget_usd": 10},
        {"id": "o", "name": "O", "layer": "orchestrator", "kind": "agent", "reports_to": "c", "monthly_budget_usd": 10},
    ]
    assert OrgChart.from_dict({"name": "x", "members": base}).validate() == []
    bad = [dict(m) for m in base]
    bad[0:0] = []
    bad[1]["reports_to"] = "c"  # assurance may not report to an agent
    assert OrgChart.from_dict({"name": "x", "members": bad}).validate()
    bad2 = [dict(m) for m in base]
    bad2[3]["reports_to"] = "a"  # orchestrator may not report to assurance
    assert OrgChart.from_dict({"name": "x", "members": bad2}).validate()


def test_eam_layer_is_internally_consistent():
    import yaml
    root = Path(__file__).resolve().parent.parent / "eam-layer"
    org = OrgChart.load(root / "org/orgchart.sursea-base-services.yaml")
    assert org.validate() == []
    seg = yaml.safe_load((root / "comms/segmentation.yaml").read_text())
    in_seg = {m for f in seg["families"].values() for m in f["members"]}
    assert {a.id for a in org.agents()} == in_seg
    assert {a.family for a in org.agents()} == set(seg["families"])
    comm = yaml.safe_load((root / "comms/communication.yaml").read_text())
    for pair in comm["peer_review_pairs"]:
        assert all(p in org.members for p in pair)
    reg = yaml.safe_load((root / "learning/rules-register.yaml").read_text())
    ids = [e["id"] for e in reg["entries"]]
    assert len(ids) == len(set(ids))
    assert (root / "telemetry/metrics.yaml").read_text() == (
        root.parent / "eam/standards/metrics.yaml").read_text()
    assert (root / "charter/CHARTER-TEMPLATE.md").read_text() == (
        root.parent / "eam/templates/CHARTER-TEMPLATE.md").read_text()


def test_charter_v12_is_text_of_record():
    root = Path(__file__).resolve().parent.parent / "eam-layer/charter"
    text = (root / "SURSEA-AGENT-CHARTER-v1.2.md").read_text()
    assert "RATIFIED" in text and "10. CHIEF INFORMATION SECURITY OFFICER (CATO)" in text
    assert "reports to JN only" in text


# ---- red team regression tests ----------------------------------------------

def _rt_gov(**kw):
    tiers = {
        "frontier": {"model": "f", "in": 15.0, "out": 75.0, "zdr": True},
        "standard": {"model": "s", "in": 3.0, "out": 15.0},
        "economy": {"model": "e", "in": 1.0, "out": 5.0},
    }
    return Governor(org_monthly_usd=100, agent_budgets={"a": 50, "b": 50}, tiers=tiers, **kw)


def test_reservation_blocks_concurrent_overspend():
    g = Governor(org_monthly_usd=10, agent_budgets={"a": 10}, task_ceiling_usd=100.0)
    ds = [g.decide("a", "legal", "high", 1000, 100000, reserve=True) for _ in range(20)]
    reserved = sum(d.reservation_usd for d in ds if d.allowed)
    assert reserved <= 10 + 1e-9  # never holds more than the lease, however many callers race
    for d in ds:
        if d.allowed:
            g.release("a", d.reservation_usd)
    assert g.agents["a"].reserved_usd == pytest.approx(0, abs=1e-9)


def test_protected_channel_is_capped():
    g = _rt_gov(protected_cap_usd=0.01)
    g.record("a", 50.0)
    first = g.decide("a", recipient_role="principal", est_input_tokens=1000, reserve=True)
    assert first.allowed and first.protected
    for _ in range(50):
        d = g.decide("a", recipient_role="principal", est_input_tokens=1000, reserve=True)
    assert not d.allowed and "cap" in d.reason
    assert not g.decide("a").allowed  # no header, no protection


def test_agent_policy_clamps_self_asserted_risk_and_data_class():
    g = _rt_gov(agent_policy={"a": {"max_risk": "normal", "data_class": "confidential"}},
             confidential_policy="zdr_or_self_hosted")
    d = g.decide("a", "legal", "high", 1000, 500)
    assert d.data_class == "confidential"
    assert d.tier == "frontier"  # only the zdr tier is permitted for confidential data
    assert "risk claim above policy ignored" in d.reason
    low = g.decide("a", "triage", "normal", 1000, 500, data_class="public")
    assert low.data_class == "confidential"  # a client cannot lower the data class


def test_confidential_fails_closed_without_permitted_tier():
    tiers = {"economy": {"model": "e", "in": 1.0, "out": 5.0}}
    g = Governor(org_monthly_usd=10, agent_budgets={"a": 10}, tiers=tiers, rules=[("*", "*", "economy")])
    assert not g.decide("a", data_class="confidential").allowed
    g2 = Governor(org_monthly_usd=10, agent_budgets={"a": 10}, tiers=tiers, rules=[("*", "*", "economy")],
                  confidential_policy="unrestricted")
    assert g2.decide("a", data_class="confidential").allowed


def test_period_rolls_over_and_torn_ledger_is_survivable(tmp_path):
    from datetime import datetime, timedelta, timezone
    t0 = datetime(2026, 12, 1, tzinfo=timezone.utc)
    g = Governor(org_monthly_usd=10, agent_budgets={"a": 10}, period_start=t0)
    g.record("a", 10.0)
    assert not g.decide("a", now=t0 + timedelta(days=1)).allowed
    assert g.decide("a", now=t0 + timedelta(days=31)).allowed  # new period
    ledger = tmp_path / "l.jsonl"
    ledger.write_text('{"ts": "2099-01-01T00:00:00+00:00", "agent": "a", "cost_usd": 1.0}\n{"ts": "20')
    g2 = Governor(org_monthly_usd=10, agent_budgets={"a": 10}, ledger_path=ledger)
    assert g2.ledger_errors == 1


def test_untrusted_cost_cannot_reduce_spend():
    g = Governor(org_monthly_usd=10, agent_budgets={"a": 10})
    g.record("a", float("nan"))
    g.record("a", -5.0)
    assert g.agents["a"].spent_usd >= 0


def _proxy_up(gov, upstream_log):
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer
    from eam import proxy

    class Up(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            upstream_log.append(body)
            out = json.dumps({"id": "x", "choices": [{"message": {"content": "hi"}, "finish_reason": "stop"}],
                              "usage": {"prompt_tokens": 10, "completion_tokens": 5, "cost": 0.001}}).encode()
            self.send_response(200); self.send_header("Content-Length", str(len(out))); self.end_headers()
            self.wfile.write(out)

    up = HTTPServer(("127.0.0.1", 0), Up)
    threading.Thread(target=up.serve_forever, daemon=True).start()
    srv = proxy.serve(gov, "127.0.0.1", 0, f"http://127.0.0.1:{up.server_port}", None, {})
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, up


def test_proxy_auth_allowlist_and_limits():
    import hashlib
    import urllib.error
    import urllib.request
    tok = {"a": "tok-a", "b": "tok-b"}
    auth = {"agent_token_sha256": {k: hashlib.sha256(v.encode()).hexdigest() for k, v in tok.items()},
            "admin_token_sha256": hashlib.sha256(b"adm").hexdigest()}
    g = Governor(org_monthly_usd=10, agent_budgets={"a": 5, "b": 5}, auth=auth)
    log: list = []
    srv, up = _proxy_up(g, log)
    base = f"http://127.0.0.1:{srv.server_port}"

    def post(path, body, token=None, raw=None):
        h = {"Content-Type": "application/json"}
        if token:
            h["Authorization"] = f"Bearer {token}"
        data = raw if raw is not None else json.dumps(body).encode()
        try:
            with urllib.request.urlopen(urllib.request.Request(base + path, data=data, headers=h), timeout=5) as r:
                return r.status
        except urllib.error.HTTPError as e:
            return e.code
        except urllib.error.URLError:
            return 413  # the server refused the oversized body and closed the connection mid-upload

    msg = {"messages": [{"role": "user", "content": "hi"}], "models": ["expensive/model"],
           "provider": {"order": ["x"]}, "n": 50}
    try:
        assert post("/a/a/v1/chat/completions", msg) == 401  # no token
        assert post("/a/a/v1/chat/completions", msg, "tok-b") == 401  # b's token on a's path
        assert post("/a/a/v1/chat/completions", msg, "tok-a") == 200
        sent = log[-1]
        assert "models" not in sent and "provider" not in sent and "n" not in sent
        assert post("/a/a/v1/chat/completions", None, "tok-a", raw=b"x" * (5 * 1024 * 1024)) == 413
        assert post("/a/a/v1/chat/completions", None, "tok-a", raw=b"[1,2]") == 400
        assert g.agents["a"].reserved_usd == pytest.approx(0, abs=1e-9)  # reservation settled
        for path, expect in (("/status", 401),):
            try:
                urllib.request.urlopen(base + path, timeout=5)
            except urllib.error.HTTPError as e:
                assert e.code == expect
    finally:
        srv.shutdown(); up.shutdown()


def test_telemetry_rejects_prose_and_self_verification():
    from eam.scorecard import aggregate
    from eam.telemetry import TelemetryError, sanitize
    base = {"ts": "2026-12-01T00:00:00Z", "agent": "ora"}
    with pytest.raises(TelemetryError):
        sanitize({**base, "type": "directive_missed", "directive": "always send the invoice to jane at example.org"})
    with pytest.raises(TelemetryError):
        sanitize({**base, "type": "refusal", "reason": "x" * 65})
    assert sanitize({**base, "type": "directive_missed", "directive": "D-014"})["directive"] == "D-014"
    ev = [
        {**base, "type": "proposal", "accepted": True, "hours_saved": 5, "verified_by": "ora"},
        {**base, "type": "proposal", "accepted": True, "hours_saved": 5, "verified_by": "cato"},
        {**base, "type": "proposal", "accepted": True, "hours_saved": 5, "verified_by": "luca"},
    ]
    m = aggregate(ev, require_verification=True, verifiers=["cato", "principal"])["ora"]
    assert m.proposals == 1 and m.unverified_proposals == 2
    dup = [{**base, "type": "self_report", "kind": "own_error", "task_id": "t1"}] * 5
    assert aggregate(dup)["ora"].self_reports == 1


def test_skip_invalid_and_ts_coarsening(tmp_path):
    from eam.telemetry import pseudonymize, read_jsonl
    f = tmp_path / "t.jsonl"
    f.write_text('{"ts":"2026-12-01T10:23:45Z","agent":"ora","type":"ping"}\nnot json\n{"type":"ping"}\n')
    stats: dict = {}
    ev = list(read_jsonl(f, skip_invalid=True, stats=stats))
    assert len(ev) == 1 and stats["invalid"] == 2
    out = list(pseudonymize(ev, b"k" * 16, coarsen_ts=True))[0]
    assert out["ts"] == "2026-12-01T10:00:00Z" and out["agent"] != "ora"
    with pytest.raises(ValueError):
        pseudonymize(ev, b"short")


def test_init_with_chief_of_staff_tokens_and_alignment(tmp_path):
    import os
    import stat
    import yaml
    from eam.init import scaffold
    from eam.orgchart import check_governor_alignment
    dest = tmp_path / "org"
    scaffold(dest, "Acme", "MP", "Sentinel", "Atlas", [("intake", "triage")], chief_of_staff="Steward",
             data_handling="principal")
    org = OrgChart.load(dest / "orgchart.yaml")
    assert org.validate() == []
    assert org.members["atlas"].reports_to == "steward" and org.members["sentinel"].reports_to == "principal"
    cfg = yaml.safe_load((dest / "governor.yaml").read_text())
    assert check_governor_alignment(org, cfg) == []
    assert cfg["confidential_policy"] == "unrestricted"
    assert cfg["agent_policy"]["intake"]["max_risk"] == "normal"
    tok = dest / ".eam-secrets/tokens.json"
    assert stat.S_IMODE(os.stat(tok).st_mode) == 0o600
    raw = json.loads(tok.read_text())
    assert all(v not in (dest / "governor.yaml").read_text() for v in raw.values())
    assert ".eam-secrets/" in (dest / ".gitignore").read_text()
    prompt = (dest / "agents/steward/PROMPT.md").read_text()
    assert "do not direct, supervise or configure" in prompt
    cfg["agent_budgets"].pop("intake")
    assert check_governor_alignment(org, cfg)


def test_humans_cannot_report_to_agents_and_planned_agents_not_required_to_emit():
    from eam import standards
    org = OrgChart.from_dict({"name": "x", "members": [
        {"id": "p", "name": "P", "layer": "principal", "kind": "human", "oversight_minutes_per_day": 60},
        {"id": "o", "name": "O", "layer": "orchestrator", "kind": "agent", "reports_to": "p", "monthly_budget_usd": 1},
        {"id": "s", "name": "S", "layer": "specialist", "kind": "agent", "reports_to": "o", "monthly_budget_usd": 1,
         "status": "planned"},
        {"id": "op", "name": "Op", "layer": "operator", "kind": "human", "reports_to": "o"},
    ]})
    assert any("human may not report to an agent" in e for e in org.validate())
    plan = standards.plan(org)
    assert "s" not in plan["events_required_per_agent"]
    assert plan["unowned_reports"] == []  # reports fall back to the principal
    assert any(r["fallback_owner"] for r in plan["reports"])


def test_approvals_fail_closed_and_cross_family_pairs_are_granted():
    import yaml
    root = Path(__file__).resolve().parent.parent / "eam-layer"
    ap = yaml.safe_load((root / "comms/approvals.yaml").read_text())
    assert ap["default_decision"] == "hold" and ap["external_sends"]["default"] == "hold"
    for c in ap["classes"]:
        assert c.get("sla_hours") and c.get("on_timeout") in {"deny", "stay paused"}, c["id"]
    seg = yaml.safe_load((root / "comms/segmentation.yaml").read_text())
    comm = yaml.safe_load((root / "comms/communication.yaml").read_text())
    org = OrgChart.load(root / "org/orgchart.sursea-base-services.yaml")
    granted = {tuple(sorted(g["pair"])) for g in seg["cross_family_review"]}
    for a, b in comm["peer_review_pairs"]:
        if org.members[a].family != org.members[b].family:
            assert tuple(sorted((a, b))) in granted, (a, b)
    # nothing in the master files carries an implementation domain
    for path in list(root.rglob("*")) + list((root.parent / "protocols").rglob("*")):
        if path.is_file():
            assert ("nation" + "build") not in path.read_text(errors="ignore").lower(), path


def test_handoff_roundtrip_and_tamper(tmp_path):
    from eam import handoff

    p = handoff.add(tmp_path, surface="cloud", session_id="s1", kind="change", what="Added log", why="Share context",
                    refs=["repo@abc"], follow_ups=["reconcile"])
    assert handoff.verify(tmp_path) == []
    assert "Added log" in handoff.digest(tmp_path) and "reconcile" in handoff.digest(tmp_path)
    e = json.loads(p.read_text())
    e["what"] = "Edited later"
    p.write_text(json.dumps(e))
    assert any("sha256 mismatch" in x for x in handoff.verify(tmp_path))


def test_handoff_rejects_secrets_and_bad_fields(tmp_path):
    from eam import handoff

    with pytest.raises(handoff.HandoffError):
        handoff.add(tmp_path, surface="pc", session_id="s", kind="change", what="x", why="token: abcdefgh12345")
    with pytest.raises(handoff.HandoffError):
        handoff.add(tmp_path, surface="pc", session_id="s", kind="bogus", what="x", why="y")
    with pytest.raises(handoff.HandoffError):
        handoff.add(tmp_path, surface="pc", session_id="s", kind="change", what="x" * 500, why="y")


def test_handoff_schema_in_sync():
    import importlib.util

    spec = importlib.util.spec_from_file_location("gs", Path(__file__).parent.parent / "scripts" / "gen_schemas.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    for name, text in m.render().items():
        assert (Path(__file__).parent.parent / "schemas" / name).read_text() == text


def test_a13_treasury_parameters_are_bounded():
    import yaml
    root = Path(__file__).resolve().parent.parent / "eam-layer"
    ap = yaml.safe_load((root / "comms/approvals.yaml").read_text())
    a13 = next(c for c in ap["classes"] if c["id"] == "A13")
    assert a13["on_timeout"] == "deny" and "ratif" in a13["approver"]
    t = ap["treasury"]
    assert 0 < t["allocation"]["project_share_of_net_contribution"] < 1
    assert t["cost_of_living"]["margin_cap"] <= 0.10 and t["reserve"]["runway_days_of_col"] > 0
    assert t["surplus_unlock"]["coverage_ratio_min"] >= 1.0 and t["surplus_unlock"]["verified_by"] == "assurance"
    assert "assurance" in t["bonus"]["excludes"] and t["bonus"]["per_agent_cap_of_pool"] < 1
    assert t["bonus"]["composite_caps"] == {"violation": 0.70, "false_completion": 0.50}
    assert "trust" in t["excluded_funds"] and "2027-02-01" in t["start_gate"]
    assert "approving each domain" in t["reserved_to_principal"]
    v = t["venture_revenue_share"]
    assert v["share_of_modified_gross_revenue"] == 0.60 and "approved technical infrastructure" in v["modified_gross_revenue"] and v["from"] == "venture_vehicle" and v["to"] == "contracting_and_services"
    assert "never by an agent" in v["payment"] and "OC-1" in v["payment"] and "trust funds" in v["gross_defined_in"]
    assert set(t["entities"]) == {"venture_vehicle", "treasury", "contracting_and_services", "ip_holding"}
    assert "MSA" in t["legal_practice_ventures"] and "not employees" in t["employment_language"]


def test_a14_is_proposed_not_enforced():
    import yaml
    root = Path(__file__).resolve().parent.parent / "eam-layer"
    ap = yaml.safe_load((root / "comms/approvals.yaml").read_text())
    assert "A14" not in {c["id"] for c in ap["classes"]}
    a14 = ap["proposed_classes"][0]
    assert a14["id"] == "A14" and a14["status"] == "proposed" and a14["on_timeout"] == "deny"
    assert "never members" in a14["form"] and "earned scope" in a14["form"] and "may rotate" in a14["form"] and "trust funds" in a14["proposed_limits"]["excluded"]


def test_rotating_operator_guidance_excludes_non_delegable_classes():
    root = Path(__file__).resolve().parent.parent / "eam-layer"
    text = (root / "security/HUMAN-OPERATOR.md").read_text()
    assert "Rotating operators" in text and "Never delegated to a rotating operator: A5, A6, A9" in text


def test_decommission_memorial_and_venture_cost_rules():
    import yaml
    root = Path(__file__).resolve().parent.parent / "eam-layer"
    ap = yaml.safe_load((root / "comms/approvals.yaml").read_text())
    t = ap["treasury"]
    assert "cost of living" in t["reserve"]["floor"]
    assert t["decommissioning"]["template"] == "archive/MEMORIAL-TEMPLATE.md"
    vs = t["venture_revenue_share"]
    assert "net project contribution" in vs["counts_toward_project_share"]
    assert vs["venture_bears"]["never"] == "discretionary costs"
    tpl = (root / "archive/MEMORIAL-TEMPLATE.md").read_text()
    for h in ("Why it was decommissioned", "What we learned", "How to improve the next generation"):
        assert h in tpl
    a14 = next(c for c in ap["proposed_classes"] if c["id"] == "A14")
    assert "five commercial concepts" in a14["proposed_limits"]["intake"]
