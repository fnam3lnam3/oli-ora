# EAM agent onboarding steps

History: **held** worked the first time; **fixed** needed a fix, and the step now reflects it; **new** was added after the first launches.

Run `eam onboard new <Name>`, fill in the spec, then `eam onboard check` until it is clean and `eam onboard brief` for the agent's training block.

## A. Decide

| Step | What | Owner | History | Lesson |
|---|---|---|---|---|
| A1 | Record name, role, supervising agent and peer reviewer in the roster (auto-checked) | principal | held |  |
| A2 | Set data limits from the ratified charter text, not from the roster | principal | fixed | The roster kept an older data rule after the charter changed. Read the ratified text. |
| A3 | Mark the research arm: EAM, control, or none (auto-checked) | principal | fixed | No EAM material may reach a control agent, or the comparison is spoiled. |

## B. Identity

| Step | What | Owner | History | Lesson |
|---|---|---|---|---|
| B1 | Choose the legal entity for agent identities before any registration (auto-checked) | principal | fixed | Registrations were filed under mixed names and had to be moved to one agent-business entity. |
| B2 | Confirm a free inbox seat before promising an address (auto-checked) | operator | fixed | The mail plan's seat cap was full; one agent stayed on an old address. |
| B3 | Principal creates any consumer mail account; name must be valid for the provider (auto-checked) | principal | fixed | Hyphens were rejected; use name.suffix. Passwords and phone checks stay with the principal. |
| B4 | Buy the agent's own phone number | principal | held |  |

## C. Public site and texting registration

| Step | What | Owner | History | Lesson |
|---|---|---|---|---|
| C1 | Website shows legal name, street address, email and phone exactly as registered (auto-checked) | operator | fixed | A registration was rejected: the phone was missing from the site and the email differed. |
| C2 | Opt-in form is hosted on the registered website (auto-checked) | operator | fixed | The first opt-in proof sat on another domain. Host it on the registered site. |
| C3 | Registration uses one brand, no other firm names, correct website, age gate off unless needed (auto-checked) | operator | fixed | A misspelled website, a multi-brand DBA, another firm named in samples and a wrong age gate. |
| C4 | Get every field right before submitting (auto-checked) | operator | fixed | No edits while in review; edit notes are capped at 100 characters; blank values may be ignored, so an unwanted address line must be left out at first submit. |

## D. Instructions and training

| Step | What | Owner | History | Lesson |
|---|---|---|---|---|
| D1 | Charter text is block 1 of the live instructions (auto-checked) | operator | fixed | Two live agents lacked the charter text; a stale 'draft' label misled us. Check the live record. |
| D2 | Every stored copy of the instructions matches (auto-checked) | operator | fixed | Instructions were stored in two places; update both or the agent runs the old one. |
| D3 | Cost rules are in the instructions | operator | held |  |
| D4 | Pay and reward paragraph matches the other agents (auto-checked) | operator | held |  |
| D5 | Identity log created on day one and kept current until archived (auto-checked) | agent | fixed | The predecessor's log was its memorial at retirement; new agents start theirs on day one and never delete it. |
| D6 | Onboarding brief (charter, EAM principles, Simbiot, DAO, duties) is in the live instructions (auto-checked) | operator | new | Agents were missing shared context and had to be briefed one at a time. |

## E. Access and approvals

| Step | What | Owner | History | Lesson |
|---|---|---|---|---|
| E1 | Grant access from the role table: read-only default, least access, no deletes (auto-checked) | principal | fixed | Grants were ad hoc. Now: role table, principal approves each grant, CISO recused on own row. |
| E2 | Rules a platform can't enforce are written into instructions and added to audits (auto-checked) | ciso | fixed | A payroll approval rule existed only in instructions until an audit check was added. |
| E3 | Principal is ready before an authorization link is sent | operator | fixed | Authorization links expired after 10 minutes. |
| E4 | No secrets in the spec, the instructions, repositories, notes or chat (auto-checked) | operator | held |  |
| E5 | Approvals by email reply; supervising agent approves comms; no portals or tickets (auto-checked) | principal | fixed | Agents waited on approval portals and tickets the principal never used. |

## F. Model and runtime

| Step | What | Owner | History | Lesson |
|---|---|---|---|---|
| F1 | Use a model id that keeps prompt caching on (auto-checked) | operator | fixed | One id form disabled caching and spend jumped to about $450 in two days. |
| F2 | Give the agent its own capped model key (auto-checked) | principal | fixed | One shared key let one agent's spend block every agent. |
| F3 | Pin the agent to the current tested runtime; a push alone is not a deploy (auto-checked) | operator | fixed | Fixes were pushed but agents stayed pinned to the old runtime. |
| F4 | Stop retrying on budget errors; tell the principal once | operator | fixed | About 2,400 failed starts in 48 hours from retries with no back-off. |
| F5 | Cap tool results and calls per run | operator | fixed | Calls ran to 40,000-64,000 tokens and 50 steps. |
| F6 | Keep the agent warm 50 minutes after it wakes, inside the 1-hour cache window (auto-checked) | operator | fixed | A 15-minute idle pause dropped the warm sandbox between related wakes. |

## G. Go-live

| Step | What | Owner | History | Lesson |
|---|---|---|---|---|
| G1 | CISO reviews the setup; findings go to the principal first | ciso | held |  |
| G2 | Day-one spend and cache share checked against target (auto-checked) | operator | fixed | Check cache share above 70% before waking more agents. |
| G3 | Log the launch in the handoff log | operator | held |  |
| G4 | Add the agent to the end-of-day pack | operator | held |  |
| G5 | First Friday business-ideas memo delivered to the supervising agent | agent | new |  |

