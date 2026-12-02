"""Command line: eam validate | report | pseudonymize | ledger | route."""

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

    v = sub.add_parser("validate", help="validate an org chart and print its summary")
    v.add_argument("org")

    r = sub.add_parser("report", help="build the monthly report")
    r.add_argument("org")
    r.add_argument("telemetry")
    r.add_argument("--period", required=True, help="e.g. 2026-11")
    r.add_argument("--out", default="reports")
    r.add_argument("--bonus-pool", type=float, default=0.0)

    p = sub.add_parser("pseudonymize", help="hash identifiers for public sharing")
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
    if a.cmd == "validate":
        s = OrgChart.load(a.org).summary()
        print(json.dumps(s, indent=2))
        return 1 if s["violations"] else 0
    if a.cmd == "report":
        res = report.build(a.org, a.telemetry, a.period, a.bonus_pool)
        md, js = report.write(res, a.out)
        print(f"wrote {md} and {js}")
        return 0
    if a.cmd == "pseudonymize":
        import os

        salt = os.environ.get(a.salt_env)
        if not salt:
            print(f"set {a.salt_env} to a private random string", file=sys.stderr)
            return 2
        n = write_jsonl(a.out, pseudonymize(read_jsonl(a.telemetry), salt.encode()))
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
