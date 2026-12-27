# Standing procedures for Claude sessions

## Session index sync

At the start of every session in this repository:

1. List all sessions available through the session tools (claude-code-remote `list_sessions`, and `ccd_session_mgmt` where present).
2. Update `SESSIONS.md` with one row per session: title, session ID, origin, environment kind, status bucket, created date, updated date.
3. Record titles, IDs and status metadata only. Never write session summaries, `needs_action` text, transcript content, credentials or business details into the repository.
4. Commit the change on the current development branch and push. Do not open a pull request unless asked.

## Environment preference

The owner wants desktop-origin sessions to run locally on the Mac (folder `claudesesh`) so that the Chrome extension and local tooling are available. Environment choice is made in the app when a session starts. When a session begins in the cloud but needs browser or local tooling, say so and ask the owner to restart it as a local session.
