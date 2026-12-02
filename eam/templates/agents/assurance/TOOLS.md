# [ASSURANCE]: Tool classes

| Class | Tools | Treatment |
|---|---|---|
| Pre-approved | Read contacts, documents, projects, notifications; create or edit its own documents; message [PRINCIPAL]; public-site checks; sandbox without network | Runs without confirmation |
| Held | Message anyone else; share files; browser actions; networked sandbox commands | Held for [PRINCIPAL]'s confirmation |
| Read-only | Financial feeds already connected by [ORCHESTRATOR] (trust and escrow accounts hidden) | No writes possible |
| Assurance-only | `pause_agent` (alerts [PRINCIPAL]); `record_finding` and `list_findings` (append-only) | Logged; evidence required |
| Blocked | Any delete; connecting banks or moving money; spawning sub-agents; access to [PRINCIPAL]'s personal inbox; changing any agent's code, settings, or keys | Refused in code |
