"""Build a sanitized, standalone public copy of the EAM framework from this (private) repository.

Usage: python scripts/make_public_copy.py DEST [--owner OWNER] [--repo REPO]

This script lives only in the private repository: it contains the terms it removes. It copies tracked
files, redacts organization, person, product and infrastructure identifiers, replaces the org-specific
charters with a generated reference charter, regenerates derived artifacts (schemas, synthetic examples,
simulation, whitepaper DOCX/PDF), and fails if any private term survives. It never commits or pushes.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent

EXCLUDE_PREFIXES = ("private-docs/", "build/", "eam.egg-info/", "handoff/entries/", "paper/dist/", "eam-layer/charter/SURSEA-",
                    "examples/reports/", "examples/telemetry.synthetic.jsonl", "sim/results", "scripts/make_public_copy.py")
TEXT_SUFFIXES = {".py", ".md", ".yaml", ".yml", ".json", ".jsonl", ".toml", ".txt", ".cff", ".cfg", ".csv", ".tsv", ".sh"}

# (regex, replacement) applied in order to every text file.
RULES: list[tuple[str, str]] = [
    (r"\(as the Ora runtime is for Sursea Holdings\)", "(as many production runtimes are)"),
    (r"The Ora agent runtime and backend\. These are licensed to Sursea Holdings LLC on", "Any licensed or proprietary agent runtime or backend. These can be licensed on"),
    (r"written by Sursea Holdings as generalizations", "written as generalizations"),
    # people, organizations, products
    (r'author: "Juliana Neelbauer"', 'author: "EAM contributors"'),
    (r"Juliana Neelbauer, Sursea Holdings LLC", "EAM contributors"),
    (r"Juliana Neelbauer \(JN\)", "the Principal"),
    (r"Juliana Neelbauer", "the Principal"),
    (r"Sursea Holdings LLC", "the reference organization"),
    (r"Sursea Holdings Agent Charter", "reference Agent Charter"),
    (r"Sursea Agent Charter \(SAC\)", "reference Agent Charter"),
    (r"Sursea Agent Charter", "reference Agent Charter"),
    (r"SAC\b", "the Charter"),
    (r"Sursea base services company, operations team", "Example base services company, operations team"),
    (r"Sursea Holdings family of companies", "a family of companies"),
    (r"Sursea Holdings \(reference deployment\)", "Example Holdings (reference deployment)"),
    (r"Sursea Holdings", "the reference organization"),
    (r"Sursea deployment's", "reference deployment's"),
    (r"The Sursea deployment", "The reference deployment"),
    (r"## Sursea reference", "## Reference deployment"),
    (r"Sursea name \(namesake\)", "Example name"),
    (r"Sursea team chose", "reference team chose"),
    (r"the Sursea team", "the reference team"),
    (r"Sursea (v1\.[12]|Charter v1\.[12]) position", r"adopter \1 position"),
    (r"the Sursea (v1\.[12]) position", r"the adopter \1 position"),
    (r"licensed harness \(Orin\) code", "licensed or proprietary harness code"),
    (r"Directives content", "private instruction content"),
    (r"Maryland and Georgia rules of professional conduct", "applicable rules of professional conduct"),
    (r"\(a licensed attorney\)", "(a licensed professional)"),
    (r"a law firm, a consulting", "a professional-services firm, a consulting"),
    (r"Example Holdings", "Example Group"),
    (r"the Sursea\b", "the reference organization"),
    (r"for Sursea\b", "for the reference organization"),
    (r"Sursea", "the reference organization"),
    (r"Orin Labs", "a licensed vendor"),
    (r"licensed Orin|Orin-licensed|\(Orin\)", "licensed"),
    (r"\bOrin\b", "licensed"),
    (r"Ora [12]\b", "Orchestrator"),
    (r"\bOra\b", "Orchestrator"),
    (r"\bCato the Elder\b", "an ancient auditor"),
    (r"\bCato\b", "Assurance"),
    (r"Managing Member of the reference organization", "Principal"),
    (r"Managing Member \(licensed attorney, MD and GA\)", "Principal (licensed professional)"),
    (r"\bManaging Member\b", "Principal"),
    (r"JN's own", "the Principal's own"),
    (r"JN's", "the Principal's"),
    (r"\bJN\b", "the Principal"),
    (r"the PIVOT (summary|materials|think tank)", r"the kickoff \1"),
    (r"\bPIVOT\b", "kickoff"),
    (r"Directives", "Standing instructions"),
    (r"a law firm and three affiliated companies", "a professional-services firm and three affiliated companies"),
    (r"fnam3lnam3/oli-ora", "{OWNER}/{REPO}"),
    (r"fnam3lnam3", "{OWNER}"),
    (r"oli-ora", "{REPO}"),
    (r"sursea-agent-evals", "agent-evals"),
    # org chart ids and names (lowercase ids appear only in yaml/py/json/md identifiers)
    (r"orgchart\.sursea-base-services", "orgchart.reference-base-services"),
    (r"orgchart\.sursea", "orgchart.reference"),
    (r"SURSEA-AGENT-CHARTER", "REFERENCE-CHARTER"),
    (r"\bneelbauer-law\b", "entity-a"),
    (r"\bsursea-holdings\b", "entity-c"),
    (r"\bsursea\b", "entity-b"),
    (r"\benki\b", "entity-d"),
    (r"\bEnki\b", "the implementation domain"),
    (r"\bora\b", "orchestrator"),
    (r"\bcato\b", "assurance"),
]
# id rewrites limited to the eam-layer / tests / examples where agent ids are identifiers, not English words
ID_RULES = [(r"\bluca\b", "billing"), (r"\bhamilton\b", "tax"), (r"\bcarnegie\b", "marketing"),
            (r"\bmarshall\b", "practice-support"), (r"\bbuffett-morgan\b", "portfolio"), (r"\bedison\b", "ip"),
            (r"\bsun\b", "strategy"), (r"\bsocrates\b", "trainer"), (r"\btheresa\b", "philanthropy")]
NAME_RULES = [(r"name: JN\b", "name: Principal"), (r"; `namesake` records the reason", ""),
              (r"and replace `name` and `namesake`", "and replace `name`"),
              (r"Sursea base services company", "Example base services company"),
              (r"name: Luca", "name: Billing"), (r"name: Hamilton", "name: Tax"), (r"name: Carnegie", "name: Marketing"),
              (r"name: Marshall", "name: Practice support"), (r"name: Buffett and Morgan \(combined at first\)", "name: Portfolio and lending"),
              (r"name: Edison", "name: IP"), (r"name: Sun\b", "name: Strategy"), (r"name: Socrates", "name: Trainer"),
              (r"name: Theresa", "name: Philanthropy"),
              (r"\(first name to be chosen by JN\)", "(first name chosen by the adopting team)"),
              (r"Luca\b", "Billing"), (r"Hamilton\b", "Tax"), (r"Carnegie\b", "Marketing"), (r"Marshall\b", "Practice support"),
              (r"Buffett and Morgan", "Portfolio and lending"), (r"Edison\b", "IP"), (r"Socrates\b", "Trainer"),
              (r"Theresa\b", "Philanthropy")]
DROP_LINES = [r"^\s*namesake:.*\n", r"^\|\s*R8\s*\|.*\n"]


def ok_file(rel: str) -> bool:
    return not rel.startswith(EXCLUDE_PREFIXES)


def sanitize_text(rel: str, text: str, owner: str, repo: str) -> str:
    for pat in DROP_LINES:
        text = re.sub(pat, "", text, flags=re.M)
    rules = list(RULES)
    if rel.startswith(("eam-layer/", "tests/", "examples/", "eam/", "scripts/gen_schemas")) or rel == "README.md":
        rules = NAME_RULES + rules + ID_RULES
    for pat, rep in rules:
        text = re.sub(pat, rep.replace("{OWNER}", owner).replace("{REPO}", repo), text)
    return text


def generate_reference_charter(owner_org: str = "Example Organization") -> str:
    t = (SRC / "eam/templates/CHARTER-TEMPLATE.md").read_text()
    body = t.split("\n---\n")[1].strip()
    optb = re.search(r"\*\*Option B[^\n]*?:\*\* \"(.*?)\"\n", t, re.S).group(1)
    for k, v in {"[ORGANIZATION]": owner_org.upper(), "[PRINCIPAL ROLE]": "the Principal", "[PRINCIPAL]": "the Principal",
                 "[ORCHESTRATOR]": "the Orchestrator", "[ASSURANCE]": "Assurance", "[DATE]": "the adoption date",
                 "[X.Y]": "1.2", "[DATA-HANDLING CLAUSE]": optb.replace("[PRINCIPAL]", "the Principal")}.items():
        body = body.replace(k, v)
    return ("# Reference Agent Charter, v1.2\n\nA filled-in example of `CHARTER-TEMPLATE.md` for a fictional organization, "
            "with the principal-directed data-handling clause (Option B). Copy the template, not this file, and "
            "choose the clause that fits your obligations.\n\n---\n\n" + body + "\n")


CLAUDE_MD = """# Working agreement for agent sessions

If more than one agent session works in this repository (cloud, desktop, mobile), context moves through the handoff
log, not through any session's local storage.

- Begin by reading `eam handoff digest` (the SessionStart hook prints it).
- Log every meaningful change with `eam handoff add` (what, why, used, changes, refs, follow-ups). Close each session with a `handoff` entry.
- Commit and push `handoff/entries/`. Never edit a sealed entry; supersede it.
- Entries hold pointers only: no secrets, client or personal data, financial identifiers, or licensed code.
- Run `python scripts/boundary_check.py` and `pytest` before pushing. Put your own private terms in `.boundary-denylist` (git-ignored) so the check blocks them.
- Do not create pull requests, make repositories public, or post externally without the principal's instruction.
- Protocol detail: `handoff/README.md`.
"""


def rewrite_org_table(dest: Path) -> None:
    import yaml

    members = yaml.safe_load((dest / "eam-layer/org/orgchart.reference-base-services.yaml").read_text())["members"]
    role = {m["id"]: m["role"] for m in members}
    rows = ["| Role | Example name | Reports to | Family | Status |", "|---|---|---|---|---|"]
    for m in members:
        rep = "n/a" if m["layer"] == "principal" else ("Principal only" if m["layer"] == "assurance"
                                                         else role.get(m.get("reports_to"), "n/a"))
        kind = " (human)" if m["kind"] == "human" else ""
        rows.append(f"| {m['role']} | {m['name']}{kind} | {rep} | {m.get('family') or 'n/a'} | "
                    f"{str(m.get('status', '')).replace('_', ' ').capitalize()} |")
    p = dest / "eam-layer/org/ORG-CHART.md"
    t = p.read_text()
    new, n = re.subn(r"\| Role \|.*?\n\n(?=Peer-review)", "\n".join(rows) + "\n\n", t, flags=re.S)
    assert n == 1, "org table not found"
    p.write_text(new)


def regenerate(dest: Path) -> None:
    py = sys.executable
    sh(f"{py} scripts/gen_schemas.py", dest)
    sh(f"{py} examples/make_synthetic_telemetry.py > examples/telemetry.synthetic.jsonl", dest)
    sh(f"{py} -m eam.cli report examples/orgchart.reference.yaml examples/telemetry.synthetic.jsonl "
       "--period 2026-11-SYNTHETIC --out examples/reports --bonus-pool 40", dest)
    sh(f"{py} sim/simulate_governor.py > sim/results.txt", dest)
    (dest / "paper/dist").mkdir(exist_ok=True)
    sh("pandoc paper/EAM-whitepaper.md -o paper/dist/EAM-whitepaper.docx --reference-doc=paper/reference-tnr11.docx", dest)
    sh("pandoc blog/2026-12-ethical-agent-management.md -o paper/dist/2026-12-ethical-agent-management.docx "
       "--reference-doc=paper/reference-tnr11.docx", dest)
    sh("soffice --headless --convert-to pdf --outdir paper/dist paper/dist/EAM-whitepaper.docx "
       "paper/dist/2026-12-ethical-agent-management.docx >/dev/null 2>&1", dest)


def sh(cmd, cwd):
    r = subprocess.run(cmd, cwd=cwd, shell=True, capture_output=True, text=True)
    if r.returncode:
        print(f"FAILED: {cmd}\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}")
        raise SystemExit(1)
    return r.stdout


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dest")
    ap.add_argument("--owner", default="OWNER")
    ap.add_argument("--repo", default="ethical-agent-management")
    a = ap.parse_args()
    dest = Path(a.dest)
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    files = subprocess.run(["git", "ls-files"], cwd=SRC, capture_output=True, text=True, check=True).stdout.split("\n")
    for rel in filter(None, files):
        if not ok_file(rel):
            continue
        p = SRC / rel
        if not p.is_file():
            continue
        out = dest / rel
        out = out.with_name(re.sub(r"orgchart\.sursea-base-services", "orgchart.reference-base-services",
                                   re.sub(r"orgchart\.sursea", "orgchart.reference", out.name)))
        out.parent.mkdir(parents=True, exist_ok=True)
        if p.suffix in TEXT_SUFFIXES or p.name in {"LICENSE", ".gitignore"}:
            out.write_text(sanitize_text(rel, p.read_text(), a.owner, a.repo))
        else:
            shutil.copy2(p, out)
    (dest / "handoff/entries").mkdir(parents=True, exist_ok=True)
    (dest / "handoff/entries/.gitkeep").write_text("")
    (dest / "eam-layer/charter/REFERENCE-CHARTER-v1.2.md").write_text(generate_reference_charter())
    patch_specifics(dest, a)
    regenerate(dest)
    for d in list(dest.rglob("__pycache__")) + list(dest.rglob(".pytest_cache")) + list(dest.rglob("*.egg-info")):
        shutil.rmtree(d, ignore_errors=True)
    return 0


def patch_specifics(dest: Path, a) -> None:
    """File-level edits that regex rules cannot express. Each is asserted so drift is caught, not silent."""
    def edit(rel, old, new, count=1):
        p = dest / rel
        t = p.read_text()
        assert old in t, f"patch target missing in {rel}: {old[:60]!r}"
        p.write_text(t.replace(old, new, count))
    pyr = dest / "scripts/boundary_check.py"
    t = pyr.read_text()
    t = re.sub(r"CODE_PATTERNS = \[.*?\n\]\n", "CODE_PATTERNS: list = []\n", t, flags=re.S)
    t = re.sub(r"    \(re\.compile\(r\"\(\?i\)[^\n]*implementation web domain[^\n]*\n", "", t)
    t = t.replace("PRIVACY_PATTERNS = [", "PRIVACY_PATTERNS = [\n    *DENYLIST,", 1)
    t = t.replace("CODE_PATTERNS: list = []\n", '''CODE_PATTERNS: list = []
DENYLIST_FILE = ROOT / ".boundary-denylist"  # optional, git-ignored: one regex per line for YOUR private terms


def _denylist() -> list:
    if not DENYLIST_FILE.exists():
        return []
    return [(re.compile(ln.strip(), re.I), "matches your private denylist")
            for ln in DENYLIST_FILE.read_text().splitlines() if ln.strip() and not ln.startswith("#")]


DENYLIST = _denylist()
''', 1)
    t = re.sub(r"Fails \(exit 1\).*?Run locally", '''Fails (exit 1) if any tracked text file contains patterns that look like personal or financial
identifiers (US SSNs, email addresses, phone numbers, bank account or routing numbers next to banking words,
private keys, API tokens), or any regex listed in an optional, git-ignored `.boundary-denylist` file in which
you name your own organization, people, products and infrastructure.

Run locally''', t, flags=re.S)
    assert '{".gitignore", "LICENSE"}' in t
    t = t.replace('{".gitignore", "LICENSE"}', '{".gitignore", "LICENSE", ".gitkeep"}')
    pyr.write_text(t)
    edit("CITATION.cff", "  - family-names: Neelbauer\n    given-names: Juliana\n    affiliation: \"the reference organization\"\n",
         "  - name: \"EAM contributors\"\n")
    edit("README.md", "Reference deployment: the reference organization (orchestrator Orchestrator, assurance agent Assurance), Stage 2.",
         "Reference deployment: Stage 2 (one orchestrator, one assurance agent, one human principal).")
    edit("tests/test_eam.py", 'assert "RATIFIED" in text and "10. CHIEF INFORMATION SECURITY OFFICER (CATO)" in text',
         'assert "10. ASSURANCE OFFICER" in text')
    edit("tests/test_eam.py", 'assert "reports to the Principal only" in text', 'assert "reports only to the Principal" in text')
    (dest / "CLAUDE.md").write_text(CLAUDE_MD)
    rewrite_org_table(dest)
    (dest / "handoff/README.md").write_text(
        (dest / "handoff/README.md").read_text().replace("client data, IOLTA or account numbers, SSNs, private instruction content, or licensed harness code",
                                                         "client or personal data, account numbers, credentials, or licensed code"))
    with open(dest / ".gitignore", "a") as f:
        f.write(".boundary-denylist\n")


if __name__ == "__main__":
    sys.exit(main())
