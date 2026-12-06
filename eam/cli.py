"""Command line: eam init | validate | report | pseudonymize | ledger | route."""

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

    a = ap.parse_args(argv)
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
