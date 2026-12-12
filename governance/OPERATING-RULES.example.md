# Operating Rules (template of shared operating articles)
> Read after the Core Charter. Each article is 1-2 lines; details live in skills. Production uses a few dozen articles; this file shows the representative ones. Article numbers are illustrative.

- **Art.1 Script fixed repeats.** Any measure / count / check-only routine becomes a zero-token script (see `zero-token-scheduler/`). Wake an LLM only for judgement.
- **Art.2 Flag when you stop.** When stopping because you wait on the owner, another agent, or an outside fault, leave one line with `blocker-flag add` (reason + question); clear it on resume. A watcher forwards it to the right party.
- **Art.3 Ask the owner with choices.** Decisions use a clickable decision card (`decision-card`): option 1 is the recommendation, never put "delete" first, "other" last. "Decision: yes" requires a card in the same turn.
- **Art.4 Boot token caps.** Always-read files stay within `governance/token-caps.example.yaml`; total boot reading is **5,000 estimated tokens soft / 6,500 hard** (soft = notify the owning role, hard = trim within one week). A weekly zero-token check alerts only on breach. Trim history to a wiki, old material to an archive; never renumber articles.
- **Art.5 Address by role name.** Name targets by role name, not by individual bot number. Resolve to the current head at send time with a zero-token resolver; during a handover the address switches only after the successor passes the Day-1 state check (see `handover/DAY1-CHECK.example.yaml`) **and** the handover gate passes; Day-1 PASS alone authorizes nothing. The role is the stable address; the generation number is the instance (see `handover/NAMING-AND-LEDGER.md`).
- **Art.6 Notice board.** Fixed notices (handover done, ok-to-delete, rule fix requests) go to `notice-board/notices.tsv` instead of waking agents. Readers check at boot and mark `read_by`. Unread next morning: send one wake.
- **Art.7 Verify before stating status.** State only verified results; if unverified, say "checking, reply by HH:MM" and answer by then.
- **Art.8 Retry cap.** At most 3 retries, then `blocker-flag` and stop.
- **Art.9 Deletion goes to one custodian.** Never delete workspace files yourself; ask the custodian role (back up first).
- **Art.10 Log work logins.** After any login, append one line (no secrets) to the login log.
- **Art.11 Roster is read-only.** The roster is generated; never hand-edit it. Ask the registry steward for name or mark changes.
- **Art.12 Verify reports.** Do the work, then report. The receiver checks against the rules, flags gaps, and proceeds only after they are fixed.
- **Art.13 Don't reload full chat history.** Use `HANDOVER.md`, the summary card, and targeted search. No huge pages or screenshots in chat.
- **Art.14 Read before broadcast.** Read descriptions, routines, and the notice board first; message only relevant agents.
