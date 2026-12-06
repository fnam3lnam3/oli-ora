"""License and privacy boundary check for the public EAM repository.

Fails (exit 1) if any tracked text file:
  * imports or names licensed private code (the Ora harness, the Bedrock API,
    Orin Labs packages, Django models from the private backend), or
  * contains patterns that look like personal or financial identifiers
    (US SSNs, email addresses, phone numbers, bank account or routing numbers next to banking words,
    private keys, API tokens).

Run locally before every push and in CI: python scripts/boundary_check.py
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SELF = Path(__file__).resolve()

CODE_PATTERNS = [
    (re.compile(r"^\s*(from|import)\s+(harness|bedrock|cloud|defaults|tracing|orinlabs)\b", re.M),
     "imports licensed private code"),
    (re.compile(r"\bdjango\b", re.I), "references the private Django backend"),
    (re.compile(r"github\.com/orinlabs/(harness|bedrock)", re.I), "links licensed private source"),
]
PRIVACY_PATTERNS = [
    (re.compile(r"(?i)nationbuild"), "implementation web domain in master files (use Enki; the domain belongs to one deployment)"),
    (re.compile(r"\b(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b"), "looks like an SSN"),
    (re.compile(r"(?i)\b(acct|account|aba|routing|iolta)\b[^\n]{0,24}\b\d{8,17}\b"),
     "looks like a bank account or routing number"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "private key"),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@(?!(?:example\.(?:com|org|net)|anthropic\.com|users\.noreply\.github\.com)\b)[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}\b"),
     "real-looking email address (use example.org)"),
    (re.compile(r"(?<![\d.])\+?1?[ .-]?\(?[2-9]\d{2}\)?[ .-]\d{3}[ .-]\d{4}\b"), "looks like a phone number"),
    (re.compile(r"\b(sk-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{30,}|xox[abp]-[A-Za-z0-9-]{20,})\b"),
     "API token"),
]
TEXT_SUFFIXES = {".py", ".md", ".yaml", ".yml", ".json", ".jsonl", ".toml", ".txt", ".cff", ".cfg", ".csv", ".tsv",
                 ".sh", ".ini", ".html", ".rst", ".env", ".js", ".ts"}
DOCX_SUFFIXES = {".docx"}
# Binary types that are known and reviewed. Any other untracked binary type fails the check rather than slipping by.
BINARY_ALLOWED = {".pdf", ".png", ".svg", ".gitkeep", ".dotx"}


def tracked_files() -> list[Path]:
    """Tracked files plus new, not-yet-committed files that are not git-ignored (so a pre-commit run sees them)."""
    try:
        out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=ROOT,
                             capture_output=True, text=True, check=True)
        files = [ROOT / p for p in out.stdout.splitlines()]
    except (subprocess.CalledProcessError, FileNotFoundError):
        files = [p for p in ROOT.rglob("*") if ".git" not in p.parts]
    return [p for p in files if p.is_file() and p.resolve() != SELF]


def docx_text(path: Path) -> str:
    import zipfile

    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8", "ignore")
    return re.sub(r"<[^>]+>", " ", re.sub(r"</w:p>", "\n", xml))


def main() -> int:
    problems = []
    files = tracked_files()
    for path in files:
        rel = path.relative_to(ROOT)
        if path.suffix in DOCX_SUFFIXES:
            text = docx_text(path)
        elif path.suffix in TEXT_SUFFIXES:
            text = path.read_text(errors="ignore")
        elif path.suffix in BINARY_ALLOWED or path.name in {".gitignore", "LICENSE"} or "." not in path.name:
            continue
        else:
            problems.append(f"{rel}: unreviewed file type {path.suffix or '(none)'}; add it to the checker or remove it")
            continue
        patterns = PRIVACY_PATTERNS + (CODE_PATTERNS if path.suffix == ".py" else CODE_PATTERNS[2:])
        for rx, why in patterns:
            for m in rx.finditer(text):
                line = text.count("\n", 0, m.start()) + 1
                problems.append(f"{rel}:{line}: {why}")
    if problems:
        print("Boundary check FAILED:")
        print("\n".join(problems))
        return 1
    print(f"Boundary check passed ({len(files)} files).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
