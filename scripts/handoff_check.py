"""Claude Code hooks for the handoff log. Usage: handoff_check.py start | stop

start: print the digest so the session begins with the other side's context.
stop:  block once if commits outside handoff/ exist after the newest entry.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from eam import handoff  # noqa: E402


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=20).stdout


def start() -> int:
    print(handoff.digest(ROOT))
    print("Protocol: see CLAUDE.md. Log changes with `eam handoff add` before ending the session.")
    return 0


def stop() -> int:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        payload = {}
    if payload.get("stop_hook_active"):
        return 0
    ents, _ = handoff.load_all(ROOT)
    since = ents[-1]["ts"] if ents else "1970-01-01T00:00:00Z"
    names = _git("log", f"--since={since}", "--name-only", "--pretty=format:").split()
    uncommitted = [ln[3:] for ln in _git("status", "--porcelain").splitlines()]
    pending = [n for n in names + uncommitted if not n.startswith(("handoff/", ".claude/"))]
    if not pending:
        return 0
    print(json.dumps({"decision": "block", "reason":
                      f"{len(set(pending))} file(s) changed since the last handoff entry ({since}). "
                      "Run `eam handoff add` (what, why, used, changes, refs, follow-ups), commit and push "
                      "handoff/entries/, then finish."}))
    return 0


if __name__ == "__main__":
    sys.exit({"start": start, "stop": stop}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: 2)())
