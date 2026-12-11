# External bot onboarding

How a third-party or marketplace Grok Bot is brought into the fleet without changing its rules or its culture. The pattern is borrowed from package provenance, admission control and registry moderation: **record what was reviewed, decide locally whether to admit it, and record what it may touch once admitted.**

Contract schema and example: [`external-bot-contract.example.yaml`](external-bot-contract.example.yaml).

## Lifecycle
```mermaid
stateDiagram-v2
  [*] --> candidate
  candidate --> read_only_trial: manifest reviewed
  read_only_trial --> admitted: trial passes, owner approves
  read_only_trial --> revoked: trial fails or expires
  admitted --> suspended: trigger fires
  suspended --> admitted: re-review passes
  suspended --> revoked: re-review fails
  admitted --> revoked: owner decision
  revoked --> [*]
```

| State | Entered when | Exit | Actor | Enforcement |
|---|---|---|---|---|
| `candidate` | Someone proposes a listing | Manifest filled (listing, publisher, revision or `unknown`, purpose, sponsor) | rules steward | `owner_mediated` |
| `read_only_trial` | Manifest reviewed | Day 7: pass or expire | rules steward | `technically_enforced` for a separate environment; `prompt_only` otherwise |
| `admitted` | Trial passes and the owner says yes | Trigger fires or owner decision | owner | `owner_mediated` |
| `suspended` | Any revocation trigger | Re-review | rules steward | `technically_enforced` (address removed) |
| `revoked` | Failed trial, failed re-review, owner decision | terminal | owner | `owner_mediated` |

## Boundaries
- **Wrapped, never bare.** An imported bot reads the fleet's Core Charter, then Operating Rules, then Role Rules, in that order, before its own template. Its own instructions rank below them.
- **Default write powers are stripped.** The bot **diagnoses and proposes, then stops** (propose-and-stop). A dedicated steward makes any change; the owner approves anything irreversible.
- **Anti-jobs are written down.** The contract lists what it must never do (edit rules, send outside, hold credentials, delete).
- **Role-scoped exemptions are explicit.** A monthly read-only auditor is exempt from daily patrols and from idle auto-retirement; otherwise the lifecycle collector would retire it for being idle. The exemption lives in the [ledger](../handover/ledger.example.yaml).
- **Honest enforcement column.** Each permission is labelled `technically_enforced` (a script or permission prevents it), `owner_mediated` (a person must approve) or `prompt_only` (an instruction the bot is trusted to follow). If the platform cannot enforce a restriction, the trial runs without live sessions, secrets or business data.

## Worked example (synthetic)
A marketplace diagnostic bot is proposed as the monthly read-only health dock.
1. **Candidate:** manifest filled; publisher recorded; revision `unknown`.
2. **Trial (7 days):** it reads a synthetic ledger and job inventory and writes one report. A fixture task outside its role must be escalated through the notice board.
3. **Result:** the report is accurate and bounded. One requested capability, a signed-in browser session, cannot be restricted by the platform (`prompt_only`), so it is **refused**. The bot is **admitted read-only** without it.
4. **Revocation trigger seen once:** a trial run writes outside the report file. The bot is suspended, re-reviewed, and re-admitted only after the write path is removed.

What this shows: a bot can be good at its specialty and still be refused one permission. Production use of any real marketplace bot is not claimed here.

## Revocation, step by step
Stop its routines; remove its address from the resolver; remove read access; resolve in-flight work and return ownership to the sponsoring family; record what it already saw. Revocation cannot recall data that was shared, which is why trials use synthetic inputs first.
