# Handoff log

Concise, machine-readable notes passed between agent sessions (the cloud session and the PC session, and any later session) so each always has the other's context. Git is the shared store because both sides can reach it.

## Protocol

1. Start of session: read the digest (`eam handoff digest`; the SessionStart hook prints it automatically).
2. During work: after each meaningful change, add an entry.
3. End of session: add a closing entry (kind `handoff`) listing open follow-ups, then commit and push `handoff/entries/` to the working branch. The Stop hook blocks once if code changed since the last entry.
4. Never edit a sealed entry. To correct one, add a new entry with status `superseded` referencing the old id.

## Entry fields

`v, id, ts, session{surface,id}, kind, status, what, why, used[], changes[], refs[], decisions[], follow_ups[], tags[], sha256`

- what: what happened. why: the reason. used: tools, skills, sources used. changes: files or systems altered. refs: where to get the materials (repo path, commit, Doc URL, artifact URL).
- kind: change, decision, tool, skill, knowledge, incident, handoff. status: done, partial, blocked, superseded.
- sha256 covers the canonical body, so edits after sealing are detected (`eam handoff verify`).

## Rules

- Pointers and metadata only. No secrets, client data, IOLTA or account numbers, SSNs, Directives content, or licensed harness code. Entries are scanned for secret patterns and the boundary check scans this folder.
- One file per entry avoids merge conflicts. Entries are small: what and why under 400 characters, lists capped.
- Shared state beyond git (Google Doc, artifacts) is referenced through `refs`, not copied.

Schema: `schemas/handoff_entry.schema.json`.

```
eam handoff add --surface cloud --session <id> --kind change --what "..." --why "..." \
  --used "tool" --changes "path" --ref "repo@commit" --follow-up "next step"
```
