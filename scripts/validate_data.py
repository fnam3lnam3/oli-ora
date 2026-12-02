"""Validate contributed performance data under data/.

Layout: data/<org-pseudonym>/<YYYY-MM>/{MANIFEST.yaml, telemetry.jsonl}

Checks: manifest fields present and consented; every event passes the
telemetry allowlist; when pseudonymized, identifiers are 12-hex keyed hashes.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from eam.telemetry import TelemetryError, read_jsonl  # noqa: E402

REQUIRED = {"org", "period", "stage", "harness", "consent", "pseudonymized", "contact_role"}
HEX12 = re.compile(r"^[0-9a-f]{12}$")
PERIOD = re.compile(r"^\d{4}-\d{2}$")


def check_month(d: Path) -> list[str]:
    errs = []
    man_p, tel_p = d / "MANIFEST.yaml", d / "telemetry.jsonl"
    if not man_p.exists() or not tel_p.exists():
        return [f"{d}: needs MANIFEST.yaml and telemetry.jsonl"]
    man = yaml.safe_load(man_p.read_text()) or {}
    missing = REQUIRED - man.keys()
    if missing:
        errs.append(f"{man_p}: missing {sorted(missing)}")
    if man.get("consent") is not True:
        errs.append(f"{man_p}: consent must be true")
    if not PERIOD.match(str(man.get("period", ""))) or str(man.get("period")) != d.name:
        errs.append(f"{man_p}: period must be YYYY-MM and match the folder name")
    try:
        events = list(read_jsonl(tel_p))
    except TelemetryError as exc:
        return errs + [str(exc)]
    if man.get("pseudonymized"):
        for n, e in enumerate(events, 1):
            for k in ("agent", "task_id", "entity"):
                if k in e and not HEX12.match(str(e[k])):
                    errs.append(f"{tel_p}:{n}: {k} is not pseudonymized")
                    break
    return errs


def main() -> int:
    base = ROOT / "data"
    months = [m for org in base.iterdir() if org.is_dir() for m in org.iterdir() if m.is_dir()] \
        if base.exists() else []
    errs = [e for m in months for e in check_month(m)]
    if errs:
        print("\n".join(errs))
        return 1
    print(f"Data check passed ({len(months)} org-months).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
