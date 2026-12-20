"""Command line: eam init | validate | report | pseudonymize | ledger | route | handoff | onboard."""

from __future__ import annotations

import argparse
import json
import sys

from eam import report
from eam.governor import Governor
from eam.orgchart import OrgChart
from eam.telemetry import ledger_to_events, pseudonymize, read_jsonl, write_jsonl


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="eam", description="Ethical Agent Management toolkit")
    sub = ap.add_subparsers(dest="cmd", required=True)

    i = sub.add_parser("init", help="scaffold a new organization (charter, prompts, org chart, governor)")
    i.add_argument("dest")
    i.add_argument("--org", required=True, help="organization name")
    i.add_argument("--principal", required=True, help="accountable human's role, e.g. 'Managing Partner'")
    i.add_argument("--assurance", default="Assurance", help="assurance agent name")
    i.add_argument("--orchestrator", default="Orchestrator", help="orchestrator agent name")
    i.add_argument("--chief-of-staff", default=None, help="optional chief of staff agent name (above the orchestrator)")
    i.add_argument("--specialist", action="append", default=[], metavar='NAME="duties"')
    i.add_argument("--budget", type=float, default=300.0, help="organization monthly budget, USD")
    i.add_argument("--data-handling", choices=["zdr", "principal"], default="zdr",
                   help="charter point 8 clause: zdr (zero-data-retention required) or principal (principal-directed)")
    i.add_argument("--force", action="store_true")

    pl = sub.add_parser("plan", help="print the standard logging and reporting plan for an org chart")
    pl.add_argument("org")
    pl.add_argument("--markdown", action="store_true")

    cv = sub.add_parser("coverage", help="list required event types each agent has not emitted")
    cv.add_argument("org")
    cv.add_argument("telemetry")
    cv.add_argument("--skip-invalid", action="store_true", help="count and skip malformed lines")

    v = sub.add_parser("validate", help="validate an org chart and print its summary")
    v.add_argument("org")
    v.add_argument("--governor", help="also cross-check against a governor.yaml")

    r = sub.add_parser("report", help="build the monthly report")
    r.add_argument("org")
    r.add_argument("telemetry")
    r.add_argument("--period", required=True, help="e.g. 2026-11")
    r.add_argument("--out", default="reports")
    r.add_argument("--bonus-pool", type=float, default=0.0)
    r.add_argument("--skip-invalid", action="store_true", help="count and skip malformed telemetry lines")

    p = sub.add_parser("pseudonymize", help="hash identifiers for public sharing")
    p.add_argument("--exact-ts", action="store_true", help="keep exact timestamps (default truncates to the hour)")
    p.add_argument("telemetry")
    p.add_argument("out")
    p.add_argument("--salt-env", default="EAM_SALT", help="env var holding the salt")

    lg = sub.add_parser("ledger", help="convert a governor/proxy ledger into llm_call telemetry")
    lg.add_argument("ledger")
    lg.add_argument("out")

    g = sub.add_parser("route", help="show the governor's decision for a request")
    g.add_argument("config")
    g.add_argument("agent")
    g.add_argument("--task-class", default="general")
    g.add_argument("--risk", default="normal")

    h = sub.add_parser("handoff", help="cross-session handoff log (add | digest | verify)")
    hs = h.add_subparsers(dest="hcmd", required=True)
    ha = hs.add_parser("add", help="append a sealed handoff entry")
    ha.add_argument("--root", default=".")
    ha.add_argument("--surface", choices=["cloud", "pc", "other"], required=True)
    ha.add_argument("--session", default="", help="session id or label")
    ha.add_argument("--kind", choices=["change", "decision", "tool", "skill", "knowledge", "incident", "handoff"],
                    default="change")
    ha.add_argument("--status", choices=["done", "partial", "blocked", "superseded"], default="done")
    ha.add_argument("--what", required=True)
    ha.add_argument("--why", required=True)
    for f in ("used", "changes", "ref", "decision", "follow-up", "tag"):
        ha.add_argument(f"--{f}", action="append", default=[], dest=f.replace("-", "_"))
    hd = hs.add_parser("digest", help="print the latest entries and open follow-ups")
    hd.add_argument("--root", default=".")
    hd.add_argument("-n", type=int, default=8)
    hd.add_argument("--json", action="store_true")
    hv = hs.add_parser("verify", help="check schema and hashes of every entry")
    hv.add_argument("--root", default=".")

    ob = sub.add_parser("onboard", help="new-agent onboarding (new | steps | check | brief | done)")
    obs = ob.add_subparsers(dest="ocmd", required=True)
    on = obs.add_parser("new", help="write an onboarding spec for a new agent")
    on.add_argument("name")
    on.add_argument("--role", required=True)
    on.add_argument("--reports-to", required=True)
    on.add_argument("--dir", default="onboarding")
    on.add_argument("--force", action="store_true")
    ost = obs.add_parser("steps", help="print the onboarding steps and their history")
    ost.add_argument("--markdown", action="store_true")
    oc = obs.add_parser("check", help="run the automatic checks and show what is still open")
    oc.add_argument("spec")
    oc.add_argument("--fetch", action="store_true", help="also fetch the website and look for the contact facts")
    obr = obs.add_parser("brief", help="write the agent's onboarding brief (training block 2)")
    obr.add_argument("spec")
    obr.add_argument("--out", help="write to this file instead of printing")
    od = obs.add_parser("done", help="mark manual steps done or skipped")
    od.add_argument("spec")
    od.add_argument("ids", nargs="+")
    od.add_argument("--skipped", metavar="REASON", help="mark as skipped, with a reason")

    a = ap.parse_args(argv)
    if a.cmd == "onboard":
        from pathlib import Path

        from eam import onboarding as obd

        if a.ocmd == "new":
            try:
                p = obd.new(a.name, a.role, a.reports_to, a.dir, a.force)
            except FileExistsError as x:
                print(x, file=sys.stderr)
                return 2
            print(f"wrote {p}; fill it in, then run: eam onboard check {p}")
            return 0
        if a.ocmd == "steps":
            if a.markdown:
                print(obd.steps_markdown())
            else:
                for s in obd.STEPS:
                    print(f"{s.id} [{s.history}] {s.title} ({s.owner})")
            return 0
        if a.ocmd == "done":
            try:
                obd.mark(a.spec, a.ids, f"skipped: {a.skipped}" if a.skipped else "done")
            except ValueError as x:
                print(x, file=sys.stderr)
                return 2
            print(f"marked {', '.join(a.ids)}")
            return 0
        spec = obd.load(a.spec)
        spec["_path"] = a.spec
        if a.ocmd == "brief":
            try:
                text = obd.brief(spec, Path(a.spec).parent)
            except ValueError as x:
                print(x, file=sys.stderr)
                return 2
            if a.out:
                Path(a.out).write_text(text)
                print(f"wrote {a.out}")
            else:
                print(text)
            return 0
        probs = obd.check(spec, Path(a.spec).parent, a.fetch)
        print(obd.report(spec, probs))
        return 1 if probs else 0
    if a.cmd == "handoff":
        from eam import handoff

        if a.hcmd == "add":
            try:
                path = handoff.add(a.root, surface=a.surface, session_id=a.session, kind=a.kind, what=a.what,
                                   why=a.why, used=a.used, changes=a.changes, refs=a.ref, decisions=a.decision,
                                   follow_ups=a.follow_up, status=a.status, tags=a.tag)
            except handoff.HandoffError as x:
                print(f"rejected: {x}", file=sys.stderr)
                return 2
            print(f"wrote {path}")
            return 0
        if a.hcmd == "digest":
            print(handoff.digest(a.root, a.n, a.json))
            return 0
        probs = handoff.verify(a.root)
        print("\n".join(probs) if probs else "ok")
        return 1 if probs else 0
    if a.cmd == "init":
        from eam.init import parse_specialists, scaffold

        files = scaffold(a.dest, a.org, a.principal, a.assurance, a.orchestrator,
                         parse_specialists(a.specialist), a.budget, a.force, a.data_handling, a.chief_of_staff)
        s = OrgChart.load(f"{a.dest}/orgchart.yaml").summary()
        print(f"wrote {len(files)} files to {a.dest}; org chart violations: {len(s['violations'])}")
        return 1 if s["violations"] else 0
    if a.cmd in {"plan", "coverage"}:
        from eam import standards

        pln = standards.plan(OrgChart.load(a.org))
        if a.cmd == "plan":
            print(standards.cadence_markdown(pln) if a.markdown else json.dumps(pln, indent=2))
            return 1 if pln["unowned_reports"] else 0
        gaps = standards.coverage(pln, list(read_jsonl(a.telemetry, skip_invalid=a.skip_invalid)))
        print(json.dumps(gaps, indent=2))
        return 1 if gaps else 0
    if a.cmd == "validate":
        org = OrgChart.load(a.org)
        s = org.summary()
        if a.governor:
            import yaml
            from eam.orgchart import check_governor_alignment

            s["violations"] += check_governor_alignment(org, yaml.safe_load(open(a.governor).read()))
        print(json.dumps(s, indent=2))
        return 1 if s["violations"] else 0
    if a.cmd == "report":
        res = report.build(a.org, a.telemetry, a.period, a.bonus_pool, a.skip_invalid)
        md, js = report.write(res, a.out)
        print(f"wrote {md} and {js}")
        return 0
    if a.cmd == "pseudonymize":
        import os

        salt = os.environ.get(a.salt_env)
        if not salt:
            print(f"set {a.salt_env} to a private random string", file=sys.stderr)
            return 2
        if len(salt) < 16:
            print(f"{a.salt_env} must be at least 16 characters", file=sys.stderr)
            return 2
        n = write_jsonl(a.out, pseudonymize(read_jsonl(a.telemetry), salt.encode(), coarsen_ts=not a.exact_ts))
        print(f"wrote {n} events to {a.out}")
        return 0
    if a.cmd == "ledger":
        n = write_jsonl(a.out, ledger_to_events(a.ledger))
        print(f"wrote {n} events to {a.out}")
        return 0
    if a.cmd == "route":
        d = Governor.from_file(a.config).decide(a.agent, a.task_class, a.risk)
        print(json.dumps(d.__dict__, indent=2))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
