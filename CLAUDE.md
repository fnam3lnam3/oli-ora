# Working agreement for agent sessions (cloud and PC)

This repository is shared by more than one Claude session. Context moves through the handoff log, not through any session's local storage.

- Begin by reading `eam handoff digest` (the SessionStart hook prints it).
- Log every meaningful change with `eam handoff add` (what, why, used, changes, refs, follow-ups). Close each session with a `handoff` entry.
- Commit and push `handoff/entries/` to the working branch. Never edit a sealed entry; supersede it.
- Entries hold pointers only: no secrets, client data, financial identifiers, Directives content, or licensed harness (Orin) code.
- Use "Enki", never the implementation domain name, in EAM master files. Run `python scripts/boundary_check.py` and `pytest` before pushing.
- Do not create PRs, make repos public, or post externally without the principal's instruction.
- Protocol detail: `handoff/README.md`.
