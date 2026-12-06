"""Cross-session handoff log: concise, machine-readable notes between agent sessions.

One JSON file per entry under handoff/entries/ (no merge conflicts between a cloud
session and a PC session). Each entry carries a sha256 over its canonical body.
Entries are metadata and pointers, never content: no secrets, no client data.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

SCHEMA_VERSION = 1
KINDS = ("change", "decision", "tool", "skill", "knowledge", "incident", "handoff")
SURFACES = ("cloud", "pc", "other")
STATUSES = ("done", "partial", "blocked", "superseded")
CAPS = {"what": 400, "why": 400}
LIST_CAPS = {"used": 12, "changes": 24, "refs": 24, "decisions": 12, "follow_ups": 12, "tags": 12}
ITEM_CAP = 300
ID_RE = re.compile(r"^\d{8}T\d{6}Z-(cloud|pc|other)-[a-z0-9-]{1,40}$")
SECRET_RES = [
    re.compile(r"\b(sk-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{30,}|xox[abp]-[A-Za-z0-9-]{20,})\b"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    re.compile(r"(?i)\b(password|passwd|secret|token|bearer)\s*[:=]\s*\S{8,}"),
]


class HandoffError(ValueError):
    pass


def _canon(body: dict) -> bytes:
    return json.dumps({k: v for k, v in body.items() if k != "sha256"}, sort_keys=True,
                      separators=(",", ":"), ensure_ascii=False).encode()


def seal(body: dict) -> dict:
    return {**body, "sha256": hashlib.sha256(_canon(body)).hexdigest()}


def _slug(s: str) -> str:
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", s.lower())).strip("-")[:40] or "entry"


def _strs(v, name):
    if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
        raise HandoffError(f"{name} must be a list of strings")
    return v


def validate(e: dict) -> list[str]:
    """Return a list of problems (empty if valid)."""
    p: list[str] = []
    if e.get("v") != SCHEMA_VERSION:
        p.append("v must be 1")
    if not ID_RE.match(str(e.get("id", ""))):
        p.append("bad id")
    try:
        datetime.strptime(str(e.get("ts")), "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        p.append("ts must be UTC like 2026-12-06T19:00:00Z")
    s = e.get("session")
    if not isinstance(s, dict) or s.get("surface") not in SURFACES or not isinstance(s.get("id", ""), str):
        p.append("session must be {surface, id}")
    if e.get("kind") not in KINDS:
        p.append("bad kind")
    if e.get("status") not in STATUSES:
        p.append("bad status")
    for k, cap in CAPS.items():
        if not isinstance(e.get(k), str) or not e[k].strip() or len(e[k]) > cap:
            p.append(f"{k} required, max {cap} chars")
    for k, cap in LIST_CAPS.items():
        try:
            v = _strs(e.get(k, []), k)
        except HandoffError as x:
            p.append(str(x))
            continue
        if len(v) > cap or any(len(x) > ITEM_CAP for x in v):
            p.append(f"{k}: max {cap} items of {ITEM_CAP} chars")
    blob = json.dumps(e, ensure_ascii=False)
    if any(r.search(blob) for r in SECRET_RES):
        p.append("looks like it contains a secret or identifier; store a pointer instead")
    if "sha256" in e and e["sha256"] != hashlib.sha256(_canon(e)).hexdigest():
        p.append("sha256 mismatch (entry edited after sealing)")
    elif "sha256" not in e:
        p.append("missing sha256")
    return p


def new_entry(*, surface, session_id, kind, what, why, used=(), changes=(), refs=(), decisions=(),
              follow_ups=(), status="done", tags=(), now: datetime | None = None) -> dict:
    now = (now or datetime.now(timezone.utc)).replace(microsecond=0)
    ts = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    body = {"v": SCHEMA_VERSION, "id": f"{now.strftime('%Y%m%dT%H%M%SZ')}-{surface}-{_slug(what)}", "ts": ts,
            "session": {"surface": surface, "id": session_id}, "kind": kind, "status": status,
            "what": what, "why": why, "used": list(used), "changes": list(changes), "refs": list(refs),
            "decisions": list(decisions), "follow_ups": list(follow_ups), "tags": list(tags)}
    e = seal(body)
    bad = validate(e)
    if bad:
        raise HandoffError("; ".join(bad))
    return e


def add(root: str | Path, **kw) -> Path:
    e = new_entry(**kw)
    d = Path(root) / "handoff" / "entries"
    d.mkdir(parents=True, exist_ok=True)
    path = d / f"{e['id']}.json"
    if path.exists():
        raise HandoffError(f"entry exists: {path.name}")
    path.write_text(json.dumps(e, indent=2, ensure_ascii=False) + "\n")
    return path


def load_all(root: str | Path) -> tuple[list[dict], list[str]]:
    """Return (entries sorted oldest first, problems). Bad files are reported, never silently dropped."""
    ents, probs = [], []
    for f in sorted((Path(root) / "handoff" / "entries").glob("*.json")):
        try:
            e = json.loads(f.read_text())
        except (OSError, json.JSONDecodeError) as x:
            probs.append(f"{f.name}: unreadable ({x})")
            continue
        bad = validate(e) if isinstance(e, dict) else ["not an object"]
        if isinstance(e, dict) and e.get("id") != f.stem:
            bad.append("id does not match filename")
        if bad:
            probs.append(f"{f.name}: " + "; ".join(bad))
        else:
            ents.append(e)
    ents.sort(key=lambda e: (e["ts"], e["id"]))
    return ents, probs


def digest(root: str | Path, n: int = 8, as_json: bool = False) -> str:
    ents, probs = load_all(root)
    recent = ents[-n:]
    open_items = [(e["id"], f) for e in ents if e["status"] != "superseded" for f in e["follow_ups"]]
    if as_json:
        return json.dumps({"entries": recent, "open_follow_ups": open_items, "problems": probs}, indent=2)
    out = [f"EAM handoff digest: {len(ents)} entries, showing latest {len(recent)}"]
    for e in reversed(recent):
        out.append(f"- {e['ts']} [{e['session']['surface']}/{e['kind']}/{e['status']}] {e['what']}")
        out.append(f"    why: {e['why']}")
        for k in ("used", "changes", "refs", "decisions", "follow_ups"):
            if e[k]:
                out.append(f"    {k}: " + " | ".join(e[k]))
        out.append(f"    id: {e['id']}")
    if open_items:
        out.append("Open follow-ups (all entries):")
        out += [f"  * {f}  ({i})" for i, f in open_items[-15:]]
    if probs:
        out.append("INTEGRITY PROBLEMS:")
        out += [f"  ! {p}" for p in probs]
    return "\n".join(out)


def verify(root: str | Path) -> list[str]:
    return load_all(root)[1]
