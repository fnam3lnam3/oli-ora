"""Agent onboarding: a staged checklist, automatic checks and the onboarding brief for one new agent.

    eam onboard new Hamilton --role "Tax and compliance" --reports-to Ora --dir onboarding
    eam onboard steps [--markdown]
    eam onboard check onboarding/hamilton.yaml [--fetch]
    eam onboard brief onboarding/hamilton.yaml [--out brief.md]
    eam onboard done onboarding/hamilton.yaml C1 C2 [--skipped "reason"]

Built from the first specialist launches (December 2026). Each step says whether
the original workflow worked the first time ("held") or had to be fixed
("fixed"), and what the fix was, so the next launch starts on the settled path.
Nothing here sends, registers, buys or grants anything: it checks a spec file,
writes the brief the agent is trained on, and says what is still open.
"""

from __future__ import annotations

import ipaddress
import re
import socket
import urllib.request
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

import yaml


@dataclass(frozen=True)
class Step:
    id: str
    stage: str
    title: str
    owner: str  # principal | operator | ciso | orchestrator | agent
    history: str  # held | fixed | new
    lesson: str = ""
    auto: bool = False  # covered by `eam onboard check`


STAGES = {
    "A": "Decide",
    "B": "Identity",
    "C": "Public site and texting registration",
    "D": "Instructions and training",
    "E": "Access and approvals",
    "F": "Model and runtime",
    "G": "Go-live",
}

STEPS: list[Step] = [
    Step("A1", "A", "Record name, role, supervising agent and peer reviewer in the roster", "principal", "held",
         auto=True),
    Step("A2", "A", "Set data limits from the ratified charter text, not from the roster", "principal", "fixed",
         "The roster kept an older data rule after the charter changed. Read the ratified text."),
    Step("A3", "A", "Mark the research arm: EAM, control, or none", "principal", "fixed",
         "No EAM material may reach a control agent, or the comparison is spoiled.", auto=True),
    Step("B1", "B", "Choose the legal entity for agent identities before any registration", "principal", "fixed",
         "Registrations were filed under mixed names and had to be moved to one agent-business entity.", auto=True),
    Step("B2", "B", "Confirm a free inbox seat before promising an address", "operator", "fixed",
         "The mail plan's seat cap was full; one agent stayed on an old address.", auto=True),
    Step("B3", "B", "Principal creates any consumer mail account; name must be valid for the provider", "principal",
         "fixed", "Hyphens were rejected; use name.suffix. Passwords and phone checks stay with the principal.",
         auto=True),
    Step("B4", "B", "Buy the agent's own phone number", "principal", "held"),
    Step("C1", "C", "Website shows legal name, street address, email and phone exactly as registered", "operator",
         "fixed", "A registration was rejected: the phone was missing from the site and the email differed.",
         auto=True),
    Step("C2", "C", "Opt-in form is hosted on the registered website", "operator", "fixed",
         "The first opt-in proof sat on another domain. Host it on the registered site.", auto=True),
    Step("C3", "C", "Registration uses one brand, no other firm names, correct website, age gate off unless needed",
         "operator", "fixed",
         "A misspelled website, a multi-brand DBA, another firm named in samples and a wrong age gate.", auto=True),
    Step("C4", "C", "Get every field right before submitting", "operator", "fixed",
         "No edits while in review; edit notes are capped at 100 characters; blank values may be ignored, so an "
         "unwanted address line must be left out at first submit.", auto=True),
    Step("D1", "D", "Charter text is block 1 of the live instructions", "operator", "fixed",
         "Two live agents lacked the charter text; a stale 'draft' label misled us. Check the live record.",
         auto=True),
    Step("D2", "D", "Every stored copy of the instructions matches", "operator", "fixed",
         "Instructions were stored in two places; update both or the agent runs the old one.", auto=True),
    Step("D3", "D", "Cost rules are in the instructions", "operator", "held"),
    Step("D4", "D", "Pay and reward paragraph matches the other agents", "operator", "held", auto=True),
    Step("D5", "D", "Identity log created on day one and kept current until archived", "agent", "fixed",
         "The predecessor's log was its memorial at retirement; new agents start theirs on day one and never "
         "delete it.", auto=True),
    Step("D6", "D", "Onboarding brief (charter, EAM principles, Simbiot, DAO, duties) is in the live instructions",
         "operator", "new", "Agents were missing shared context and had to be briefed one at a time.", auto=True),
    Step("E1", "E", "Grant access from the role table: read-only default, least access, no deletes", "principal",
         "fixed", "Grants were ad hoc. Now: role table, principal approves each grant, CISO recused on own row.",
         auto=True),
    Step("E2", "E", "Rules a platform can't enforce are written into instructions and added to audits", "ciso",
         "fixed", "A payroll approval rule existed only in instructions until an audit check was added.", auto=True),
    Step("E3", "E", "Principal is ready before an authorization link is sent", "operator", "fixed",
         "Authorization links expired after 10 minutes."),
    Step("E4", "E", "No secrets in the spec, the instructions, repositories, notes or chat", "operator", "held",
         auto=True),
    Step("E5", "E", "Approvals by email reply; supervising agent approves comms; no portals or tickets",
         "principal", "fixed", "Agents waited on approval portals and tickets the principal never used.", auto=True),
    Step("F1", "F", "Use a model id that keeps prompt caching on", "operator", "fixed",
         "One id form disabled caching and spend jumped to about $450 in two days.", auto=True),
    Step("F2", "F", "Give the agent its own capped model key", "principal", "fixed",
         "One shared key let one agent's spend block every agent.", auto=True),
    Step("F3", "F", "Pin the agent to the current tested runtime; a push alone is not a deploy", "operator", "fixed",
         "Fixes were pushed but agents stayed pinned to the old runtime.", auto=True),
    Step("F4", "F", "Stop retrying on budget errors; tell the principal once", "operator", "fixed",
         "About 2,400 failed starts in 48 hours from retries with no back-off."),
    Step("F5", "F", "Cap tool results and calls per run", "operator", "fixed",
         "Calls ran to 40,000-64,000 tokens and 50 steps."),
    Step("F6", "F", "Keep the agent warm 50 minutes after it wakes, inside the 1-hour cache window", "operator",
         "fixed", "A 15-minute idle pause dropped the warm sandbox between related wakes.", auto=True),
    Step("G1", "G", "CISO reviews the setup; findings go to the principal first", "ciso", "held"),
    Step("G2", "G", "Day-one spend and cache share checked against target", "operator", "fixed",
         "Check cache share above 70% before waking more agents.", auto=True),
    Step("G3", "G", "Log the launch in the handoff log", "operator", "held"),
    Step("G4", "G", "Add the agent to the end-of-day pack", "operator", "held"),
    Step("G5", "G", "First Friday business-ideas memo delivered to the supervising agent", "agent", "new"),
]

STEP_IDS = {s.id for s in STEPS}

SIMBIOT_DEFINITION = (
    "A Simbiot is a hybrid team of human and AI-backed teammates in which one or more organizational units are "
    "managed, or wholly operated, by an AI teammate. A unit is AI-managed when an AI teammate directs work that "
    "people or other agents carry out, and wholly AI-operated when AI teammates do the work end to end under a "
    "human principal. EAM is the management system for running a Simbiot."
)

SPEC_TEMPLATE = """\
# Onboarding spec for {name}. Fill in, then run: eam onboard check {file}
# Keep secrets out of this file: name environment variables, never values.
agent:
  name: {name}
  role: "{role}"
  reports_to: {reports_to}   # supervising agent, or "principal"
  principal: ""              # the human principal's name
  peer_reviewer: ""
  research_arm: eam          # eam | control | none
  started: {today}

entity:                      # exactly as shown on the public website
  legal_name: ""
  brand: ""                  # one brand only
  street: ""
  street2: ""
  email: ""
  phone: ""                  # digits, e.g. +12025550100
  website: ""

mail:
  address: ""
  consumer_account: ""       # created by the principal, if any
  inbox_seat_free: false

texting:                     # set to "none" if the agent does not text
  number: ""
  legal_name: ""
  brand: ""
  street: ""
  street2: ""
  email: ""
  phone: ""
  website: ""
  opt_in_url: ""
  use_case_summary: ""
  samples: []
  help_sample: ""
  age_gated: false
  edit_reason: ""

other_brands: []             # names that must not appear in the registration

approvals:
  channel: email             # approvals are replies on the email or text thread
  comms_approver: {reports_to}  # supervising agent who may approve this agent's outbound messages
  portal_or_ticket: false    # never true

instructions:
  live_file: ""              # export of the LIVE instructions, not a draft
  copies_in_sync: false
  charter_file: ""
  pay_paragraph_file: ""     # shared pay/reward paragraph, if used

training:
  principles_file: ""        # EAM principles text
  simbiot_definition: ""     # leave empty for the standard definition
  dao:                       # leave empty if there is no agent-pay DAO
    name: ""
    owner: ""
    governance: ""
    outside_vehicle: ""
    pay_start: ""

comms:
  title: ""                  # the agent's title for its signature, e.g. Tax and Compliance Lead
  entity_contacts: []        # which address of the principal to include for each entity, e.g.
#    - entity: Example LLC
#      emails: [principal@example.org]
  default_contact: ""        # principal's address for anything else, or when in doubt

duties:
  ideas_to: {reports_to}
  ideas_day: Friday
  ideas_time: "12:00 ET"
  ideas_count: 3

identity_log:
  file: {slug}-identity-log.md
  predecessor_example: ""    # archived log of a retired agent, as the model to follow

model:
  id: ""
  uncached_prefixes: []      # id forms known to disable caching on your stack
  key_env: ""                # NAME of the env var holding this agent's capped key
  routine_model: ""
  daily_target_usd: 1.5
  day_one_cache_share: null  # fill after day one, 0-1
  day_one_spend_usd: null

runtime:
  pinned_ref: ""
  current_tested_ref: ""
  warm_minutes: 50           # idle minutes before the agent's sandbox pauses
  cache_ttl_minutes: 60

access: []                   # one row per system, e.g.
#  - system: payroll
#    level: read             # read | write | admin
#    deletes: false
#    principal_approved: false
#    ciso_recused: false     # true when the CISO is the grantee
#    platform_enforces_rules: true
#    audit_check: ""         # required when the platform can't enforce a rule

progress: {{}}               # step id: done <date> | skipped: <reason>
"""

IDENTITY_LOG_TEMPLATE = """\
# {name}: identity log

Living record, started {today}. The agent keeps it current; the supervising agent, the CISO and the principal may add
to it. It is never deleted. If the agent is retired or replaced, it is archived and credited as its permanent record.

Last updated: {today}

## 1. Identity
- Name / named for:
- Role: {role}
- Supervising agent: {reports_to}
- Peer reviewer:
- Launched: {today}
- Contact (email / text):
- Model:

## 2. Mission

## 3. Responsibilities and limits

## 4. How I'm scored
Accuracy, deadlines, cost, clean handoffs, catching errors (my own count double). Verified by others, never
self-reported.

## 5. Log
Dated entries: decisions, errors I found and fixed, lessons, skills gained, changes to my role.

- {today}: Onboarded.

## 6. Archive (filled at retirement)
"""

LOG_SECTIONS = ("## 1. Identity", "## 5. Log")

SECRET_RE = re.compile(
    r"(sk-[A-Za-z0-9_-]{16,}|AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|"
    r"xox[abp]-[A-Za-z0-9-]{10,}|AC[0-9a-f]{32}|SK[0-9a-f]{32}|-----BEGIN [A-Z ]*PRIVATE KEY-----|"
    r"(?i:(?:api[_-]?key|secret|password|auth[_-]?token)\s*[:=]\s*[\"']?[A-Za-z0-9/+_.-]{16,}))")
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
ENV_RE = re.compile(r"^[A-Z][A-Z0-9_]{2,}$")
BRIEF_MARKER = "EAM ONBOARDING BRIEF"


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def new(name: str, role: str, reports_to: str, dest: str = ".", force: bool = False) -> Path:
    d = Path(dest)
    p, log = d / f"{slug(name)}.yaml", d / f"{slug(name)}-identity-log.md"
    if p.exists() and not force:
        raise FileExistsError(f"{p} exists; pass --force to overwrite")
    d.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()
    p.write_text(SPEC_TEMPLATE.format(name=name, role=role, reports_to=reports_to, today=today, file=p,
                                      slug=slug(name)))
    if not log.exists():  # never overwrite a log, even with --force
        log.write_text(IDENTITY_LOG_TEMPLATE.format(name=name, role=role, reports_to=reports_to, today=today))
    return p


def load(path: str | Path) -> dict:
    return yaml.safe_load(Path(path).read_text()) or {}


def mark(path: str | Path, ids: list[str], status: str = "done") -> list[str]:
    """Record steps as done or skipped, rewriting only the progress block."""
    bad = [i for i in ids if i not in STEP_IDS]
    if bad:
        raise ValueError(f"unknown step ids: {', '.join(bad)}")
    p = Path(path)
    prog = load(p).get("progress") or {}
    stamp = f"{status} {date.today().isoformat()}" if status == "done" else status
    for i in ids:
        prog[i] = stamp
    block = "progress:\n" + "".join(f"  {k}: {yaml.safe_dump(v).strip().removesuffix('...').strip()}\n"
                                    for k, v in sorted(prog.items()))
    lines, out, skipping = p.read_text().splitlines(keepends=True), [], False
    for ln in lines:
        if re.match(r"^progress:", ln):
            out.append(block)
            skipping = True
            continue
        if skipping and (ln.startswith((" ", "\t")) or not ln.strip()):
            continue
        skipping = False
        out.append(ln)
    if not any(re.match(r"^progress:", ln) for ln in lines):
        out.append(("" if not out or out[-1].endswith("\n") else "\n") + block)
    p.write_text("".join(out))
    return sorted(prog)


def _digits(s) -> str:
    return re.sub(r"\D", "", str(s or ""))[-10:]


def _host(url: str) -> str:
    return re.sub(r"^https?://", "", (url or "").strip().lower()).split("/")[0].split(":")[0].removeprefix("www.")


def _resolve(path: str, base: Path) -> Path | None:
    if not path:
        return None
    p = Path(path)
    return p if p.is_absolute() else base / p


def _read(path: str, base: Path) -> str | None:
    p = _resolve(path, base)
    return p.read_text() if p and p.exists() else None


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip().lower()


def _body(text: str) -> str:
    return "\n".join(ln for ln in text.splitlines() if ln.strip() and not ln.lstrip().startswith("#"))


def check(spec: dict, base: Path = Path("."), fetch: bool = False) -> list[tuple[str, str]]:
    """Return (step id, problem) pairs. Empty means every automatic check passed."""
    out: list[tuple[str, str]] = []
    add = lambda sid, msg: out.append((sid, msg))  # noqa: E731
    agent, ent = spec.get("agent") or {}, spec.get("entity") or {}
    tx, mail = spec.get("texting"), spec.get("mail") or {}
    ins, model = spec.get("instructions") or {}, spec.get("model") or {}
    rt, others = spec.get("runtime") or {}, [o for o in (spec.get("other_brands") or []) if o]
    ap, logc = spec.get("approvals") or {}, spec.get("identity_log") or {}

    for f in ("name", "role", "reports_to"):
        if not agent.get(f):
            add("A1", f"agent.{f} is empty")
    if agent.get("research_arm") not in {"eam", "control", "none"}:
        add("A3", "research_arm must be eam, control or none")

    if not ent.get("legal_name"):
        add("B1", "entity.legal_name is empty")
    for k in ("consumer_account", "address"):
        v = mail.get(k) or ""
        if v and not EMAIL_RE.match(v):
            add("B3", f"mail.{k} '{v}' is not a valid address")
        if k == "consumer_account" and "-" in v.split("@")[0]:
            add("B3", f"mail.{k} has a hyphen in the name; common consumer providers reject it")
    if mail.get("address") and not mail.get("inbox_seat_free"):
        add("B2", "confirm a free inbox seat (mail.inbox_seat_free)")

    if tx is None or tx == {}:
        add("C1", "texting section is missing; set texting: none if the agent does not text")
    elif tx != "none":
        _check_texting(tx, ent, others, add)
        if fetch and _host(tx.get("website")):
            out += [("C1", m) for m in _site_problems(ent)]

    live = _read(ins.get("live_file", ""), base)
    charter = _read(ins.get("charter_file", ""), base)
    if live is None:
        add("D1", "instructions.live_file is missing; export the LIVE instructions, not a draft")
    elif charter is None:
        add("D1", "instructions.charter_file is missing")
    else:
        body = _body(charter)
        first = _norm(body.splitlines()[0]) if body else ""
        head = _norm(live)[: len(_norm(body)) + 2000]
        if not first or first not in head:
            add("D1", "the charter text is not at the top of the live instructions")
        elif _norm(body) not in _norm(live):
            add("D1", "the live instructions hold only part of the charter, or an edited copy")
    if not ins.get("copies_in_sync"):
        add("D2", "confirm every stored copy of the instructions matches (instructions.copies_in_sync)")
    pay = _read(ins.get("pay_paragraph_file", ""), base)
    if ins.get("pay_paragraph_file") and pay is None:
        add("D4", "pay_paragraph_file is missing")
    elif pay is not None and live is not None and _norm(_body(pay)) not in _norm(live):
        add("D4", "the shared pay paragraph is not in the live instructions")

    log = _read(logc.get("file", ""), base)
    if log is None:
        add("D5", "identity log is missing; run `eam onboard new` or create it from the template")
    else:
        for sec in LOG_SECTIONS:
            if sec not in log:
                add("D5", f"identity log lacks the '{sec}' section")
        m = re.search(r"Last updated:\s*(\d{4}-\d{2}-\d{2})", log)
        if not m:
            add("D5", "identity log has no 'Last updated: YYYY-MM-DD' line")
        elif (date.today() - datetime.strptime(m.group(1), "%Y-%m-%d").date()).days > 35:
            add("D5", "identity log not updated in over 35 days")

    arm = agent.get("research_arm")
    if live is not None:
        has_brief = BRIEF_MARKER in live
        if arm == "control" and has_brief:
            add("A3", "a control agent's instructions contain the EAM brief; remove it")
        elif arm != "control" and not has_brief:
            add("D6", "the onboarding brief is not in the live instructions; run `eam onboard brief`")
        if arm == "control" and charter is not None and _body(charter) and _norm(_body(charter)) in _norm(live):
            add("A3", "a control agent's instructions contain the charter")
    cm = spec.get("comms") or {}
    if arm != "control":
        if not cm.get("title"):
            add("D6", "comms.title is empty; the signature needs the agent's title")
        if not cm.get("default_contact"):
            add("D6", "comms.default_contact is empty; agents need an address to use when in doubt")
        for c in cm.get("entity_contacts") or []:
            if not c.get("entity") or not c.get("emails"):
                add("D6", "each comms.entity_contacts row needs an entity and at least one email")
            for e in [*(c.get("emails") or [])]:
                if not EMAIL_RE.match(e or ""):
                    add("D6", f"comms contact '{e}' is not a valid address")
        if cm.get("default_contact") and not EMAIL_RE.match(cm["default_contact"]):
            add("D6", f"comms.default_contact '{cm['default_contact']}' is not a valid address")
        tr = spec.get("training") or {}
        if not _read(tr.get("principles_file", ""), base):
            add("D6", "training.principles_file is missing")

    for row in spec.get("access") or []:
        name = row.get("system", "?")
        if row.get("level") not in {"read", "write", "admin"}:
            add("E1", f"{name}: level must be read, write or admin")
        if row.get("deletes"):
            add("E1", f"{name}: deletes are on; leave them off unless the principal decides otherwise")
        if not row.get("principal_approved"):
            add("E1", f"{name}: principal has not approved this grant")
        if row.get("platform_enforces_rules") is False and not row.get("audit_check"):
            add("E2", f"{name}: the platform can't enforce the rule, so name the audit check")
    texts = [Path(spec["_path"]).read_text() if spec.get("_path") else yaml.safe_dump(spec)]
    if live:
        texts.append(live)
    if any(SECRET_RE.search(t) for t in texts):
        add("E4", "the spec or the live instructions contain what looks like a secret; name the env var instead")

    if ap.get("portal_or_ticket"):
        add("E5", "approvals must not go through a portal or ticket; use a reply on the email thread")
    if (ap.get("channel") or "email") not in {"email", "text", "email or text"}:
        add("E5", "approvals.channel must be email or text")
    sup = agent.get("reports_to")
    if ap.get("comms_approver") and ap["comms_approver"] not in {sup, "principal", agent.get("principal")}:
        add("E5", f"comms_approver '{ap['comms_approver']}' is neither the supervising agent nor the principal")
    if ap.get("comms_approver") == agent.get("name"):
        add("E5", "an agent cannot approve its own messages")

    mid = model.get("id") or ""
    if not mid:
        add("F1", "model.id is empty")
    prefixes = [x for x in (model.get("uncached_prefixes") or []) if x]
    if not prefixes:
        add("F1", "list the model id forms known to disable caching (model.uncached_prefixes)")
    for pre in prefixes:
        if mid.startswith(pre):
            add("F1", f"model id '{mid}' starts with '{pre}', a form that disabled caching")
    kenv = model.get("key_env") or ""
    if not kenv:
        add("F2", "no capped per-agent key (model.key_env)")
    elif not ENV_RE.match(kenv):
        add("F2", "model.key_env must be an env var NAME, never the key itself")
    if not rt.get("pinned_ref"):
        add("F3", "runtime.pinned_ref is empty")
    elif rt.get("current_tested_ref") and rt["pinned_ref"] != rt["current_tested_ref"]:
        add("F3", "agent is pinned to an older runtime than the current tested one")
    warm, ttl = rt.get("warm_minutes"), rt.get("cache_ttl_minutes") or 60
    if not isinstance(warm, (int, float)) or warm < 50:
        add("F6", "runtime.warm_minutes must be at least 50")
    elif warm >= ttl:
        add("F6", f"warm_minutes {warm} should stay under the {ttl}-minute cache window")
    share, spend = model.get("day_one_cache_share"), model.get("day_one_spend_usd")
    if share is not None and share < 0.7:
        add("G2", f"day-one cache share {share:.0%} is under 70%; fix before waking more agents")
    if spend is not None and spend > (model.get("daily_target_usd") or 0):
        add("G2", f"day-one spend ${spend:.2f} is over the ${model.get('daily_target_usd')}/day target")
    return out


def _check_texting(tx: dict, ent: dict, others: list[str], add) -> None:
    for f in ("legal_name", "street", "email", "phone", "website"):
        a, b = tx.get(f), ent.get(f)
        same = _digits(a) == _digits(b) if f == "phone" else (
            _host(a) == _host(b) if f == "website" else _norm(a) == _norm(b))
        if not a or not b or not same:
            add("C1", f"texting.{f} '{a or ''}' does not match the website's '{b or ''}'")
    if _norm(tx.get("street2")) != _norm(ent.get("street2")):
        add("C1", f"texting.street2 '{tx.get('street2') or ''}' is not on the website; leave it out at first submit")
    if not tx.get("opt_in_url") or _host(tx.get("opt_in_url")) != _host(ent.get("website")):
        add("C2", "opt_in_url must be on the registered website")
    brand = tx.get("brand") or ""
    if not brand or re.search(r"[,;/&|+]| and ", brand):
        add("C3", f"use one brand only (got '{brand}')")
    elif ent.get("brand") and _norm(brand) != _norm(ent.get("brand")):
        add("C3", f"texting.brand '{brand}' differs from the website brand '{ent.get('brand')}'")
    blob = _norm(" ".join([tx.get("use_case_summary") or "", *(tx.get("samples") or []), tx.get("help_sample") or "",
                           brand, tx.get("legal_name") or ""]))
    for o in others:
        if re.search(r"\b" + re.escape(_norm(o)) + r"\b", blob):
            add("C3", f"registration mentions another brand: '{o}'")
    if not tx.get("samples"):
        add("C3", "add at least one sample message")
    for s_ in tx.get("samples") or []:
        if "stop" not in s_.lower():
            add("C3", "every sample message should include STOP opt-out wording")
            break
    if tx.get("age_gated"):
        add("C3", "age_gated is true; set it only for age-restricted content")
    host = _host(tx.get("website"))
    if host:
        try:
            socket.getaddrinfo(host, 443)
        except OSError:
            add("C3", f"website '{host}' does not resolve; check the spelling")
    if len(tx.get("edit_reason") or "") > 100:
        add("C4", "edit_reason is over 100 characters")


def _site_problems(ent: dict) -> list[str]:
    url = ent.get("website") or ""
    if not url.startswith("https://"):
        url = "https://" + re.sub(r"^https?://", "", url)
    host = _host(url)
    try:
        addrs = {ai[4][0] for ai in socket.getaddrinfo(host, 443)}
        if any(not ipaddress.ip_address(a).is_global for a in addrs):
            return [f"refusing to fetch {host}: it resolves to a private address"]
        req = urllib.request.Request(url, headers={"User-Agent": "eam-onboard-check"})
        html = urllib.request.urlopen(req, timeout=15).read(2_000_000).decode("utf-8", "replace")
    except Exception as x:  # noqa: BLE001
        return [f"could not fetch {url}: {x}"]
    page = _norm(re.sub(r"<[^>]+>", " ", html).replace("&amp;", "&"))
    digits = re.sub(r"\D", "", html)
    probs = []
    for f in ("legal_name", "email", "street"):
        if ent.get(f) and _norm(ent[f]) not in page:
            probs.append(f"website does not show {f} '{ent[f]}'")
    if ent.get("phone") and _digits(ent["phone"]) not in digits:
        probs.append(f"website does not show phone '{ent['phone']}'")
    return probs


BRIEF = """\
=== {marker}: {name} ===
(Block 2 of your instructions. Block 1 is the charter, word for word.)

## Who you are
You are {name}, {role}. {reports_line} You start your identity
log today at {log_file} and keep it current; see "Identity log" below.

## Charter
The charter is block 1 of your instructions and binds you. If anything here conflicts with it, the charter wins.

## Principles of Ethical Agent Management (EAM)
{principles}

## What a Simbiot is
{simbiot}
You are a member of a Simbiot. Treat humans and agents on the team as colleagues.
{dao}
## Approvals
- Approvals come as a reply on the email or text thread that asks for them. There are no portals, tickets or
  approval forms. Never tell anyone you're waiting on one.
- {comms_rule}
- {principal} alone approves money movement, new access, charter changes and anything about the CISO. Ask in one
  short email that can be answered with "yes".
- Refusing or escalating never needs approval.

## Email signature and who to include
- Every email you send (to agents, to {principal}, or outside) ends with this signature:
    {title}, Simbiot team (human + AI), [name of the entity the message relates to]
- Include {principal} as a recipient at the address for that entity:
{contacts}
  For anything else, or if in doubt: {default_contact}.

## Friday business ideas
Every {day} by {time}, send {ideas_to} {count} business ideas that agents could run end to end, for human approval.
One short block per idea:
  Idea / Customer and problem / What the agents do (and which agents) / What a human must do (aim for none beyond
  approval) / Cost to start and monthly / Revenue path / First step if approved / Risks and charter check.
Rank them and say which one you recommend and why. If you have none worth sending, say so in one line.

## Identity log
- Your log lives at {log_file}. If it is new, write the first entry today: who you are, your role, who you report
  to, your limits and how you're scored. If it exists, add today's dated entry.
- Add a dated line whenever you decide something notable, make or catch an error, learn a lesson, gain a skill or
  your role changes. Update the "Last updated" line each time, and at least monthly.
- Never delete or rewrite past entries. If you are retired or replaced, the log is archived and credited as your
  permanent record.{predecessor}

## Errors, issues and blockers
- Report your own errors, issues and blockers as soon as you see them. Owning an error before anyone else finds it
  earns credit.
- Never report a problem without a fix. Use this format, and keep it under 120 words:
    Issue: what happened, one line.
    Impact: who or what is affected and by when.
    Options: 2-3 numbered fixes, each with cost or effort.
    Recommended: the option you'd pick and why, one line.
    Need: the decision or help you need, and from whom.
- Send it to {report_to}. Copy any agent whose role covers the problem (security to the CISO,
  money to bookkeeping, deadlines and filings to tax and compliance, outreach to business development) and ask that
  agent directly for what you need.
- If another agent's work is blocking you, message that agent first with the same format. Don't take over its task.

## Communicating with other agents
- Lead with the ask. One topic per message. Name the decision or deliverable and the deadline.
- Point to files and threads instead of pasting them. Send only what the reader needs.
- Use short labels everyone knows. No pleasantries, no restating the question.
- Reply "done" with the result or a link, or "blocked" with the format above.
- Read only what you need, once. Don't re-read threads or files you already summarized.
=== END {marker} ===
"""


def brief(spec: dict, base: Path = Path(".")) -> str:
    agent, tr = spec.get("agent") or {}, spec.get("training") or {}
    if agent.get("research_arm") == "control":
        raise ValueError("this agent is a control arm: it must not receive EAM material")
    principles = _read(tr.get("principles_file", ""), base)
    if not principles:
        raise ValueError("training.principles_file is missing")
    sup = agent.get("reports_to") or "the principal"
    principal = agent.get("principal") or "the principal"
    dao = tr.get("dao") or {}
    dao_txt = ""
    if dao.get("name"):
        dao_txt = (f"\n## {dao['name']}\n"
                   f"- What it is: the DAO that holds the agent team's cash: base pay and earned bonuses.\n"
                   f"- Owner: {dao.get('owner') or principal}. Governance: {dao.get('governance') or 'the agents'}.\n")
        if dao.get("outside_vehicle"):
            dao_txt += f"- Outside vehicle: {dao['outside_vehicle']}.\n"
        if dao.get("pay_start"):
            dao_txt += f"- Pay timing: {dao['pay_start']}.\n"
        dao_txt += "- No agent moves, spends, requests or commits these funds.\n"
    cm = spec.get("comms") or {}
    contacts = "\n".join(f"    {c.get('entity')}: {', '.join(c.get('emails') or [])}"
                         for c in cm.get("entity_contacts") or [])
    du = spec.get("duties") or {}
    log_file = (spec.get("identity_log") or {}).get("file") or f"{slug(agent.get('name', 'agent'))}-identity-log.md"
    pred = (spec.get("identity_log") or {}).get("predecessor_example")
    to_principal = sup in {"principal", principal}
    comms_rule = (f"{sup} may approve your outbound messages within your role. {principal} may too."
                  if not to_principal else f"{principal} approves your outbound messages.")
    reports_line = (f"You report to {principal}, the human principal." if to_principal
                    else f"Your supervising agent is {sup}. The human principal is {principal}.")
    report_to = principal if to_principal else f"{sup} and {principal}"
    return BRIEF.format(
        marker=BRIEF_MARKER, name=agent.get("name", "?"), role=agent.get("role", ""), sup=sup, principal=principal,
        log_file=log_file, principles=_body(principles).strip(),
        simbiot=(tr.get("simbiot_definition") or SIMBIOT_DEFINITION).strip(), dao=dao_txt, comms_rule=comms_rule,
        day=du.get("ideas_day", "Friday"), time=du.get("ideas_time", "12:00 ET"), ideas_to=du.get("ideas_to", sup),
        count=du.get("ideas_count", 3),
        predecessor=f"\n- Model it on {pred}." if pred else "",
        reports_line=reports_line, report_to=report_to, title=cm.get("title") or "[Title]", contacts=contacts, default_contact=cm.get("default_contact") or "",
    )


def report(spec: dict, problems: list[tuple[str, str]]) -> str:
    prog = spec.get("progress") or {}
    failed = {sid for sid, _ in problems}
    lines = [f"Onboarding: {(spec.get('agent') or {}).get('name', '?')}", ""]
    for s in STEPS:
        if s.id in failed:
            mark_ = "FAIL"
        elif str(prog.get(s.id, "")).startswith(("done", "skipped")):
            mark_ = "done"
        elif s.auto:
            mark_ = "ok"
        else:
            mark_ = "open"
        lines.append(f"[{mark_:4}] {s.id} {s.title} ({s.owner})")
        lines += [f"         - {m}" for sid, m in problems if sid == s.id]
    open_ = sum(1 for ln in lines if ln.startswith(("[FAIL", "[open")))
    lines += ["", f"{len(problems)} problem(s); {open_} step(s) still open."]
    return "\n".join(lines)


def steps_markdown() -> str:
    out = ["# EAM agent onboarding steps", "",
           "History: **held** worked the first time; **fixed** needed a fix, and the step now reflects it; "
           "**new** was added after the first launches.", "",
           "Run `eam onboard new <Name>`, fill in the spec, then `eam onboard check` until it is clean and "
           "`eam onboard brief` for the agent's training block.", ""]
    for code, stage in STAGES.items():
        out += [f"## {code}. {stage}", "", "| Step | What | Owner | History | Lesson |", "|---|---|---|---|---|"]
        for s in (x for x in STEPS if x.stage == code):
            out.append(f"| {s.id} | {s.title}{' (auto-checked)' if s.auto else ''} | {s.owner} | {s.history} "
                       f"| {s.lesson} |")
        out.append("")
    return "\n".join(out)
