# Skill or script? One yardstick

A fleet that burns model tokens on work a script could do pays a **baseline cost** forever. A fleet that scripts work that needs judgement ships brittle automation. This page is the single yardstick the foundation roles use to route a repeated task, so the answer does not depend on who is asked. It is the decision rule behind the *Script* and *Skill* layers in [multi-layer metabolism](MULTI-LAYER-METABOLISM.md), and the gate that the [foundation team](../governance/FOUNDATION-TEAM.md) applies.

Definitions used here:
- **Skill**: instructions an agent reads and judges with (choose, word, adapt). Costs tokens every time it is read.
- **Script**: code a machine runs. Every step is "if X then Y". **Zero model calls** while it runs; same input, same result.
- **Hybrid**: the skill says "run script S, then judge its output". The fixed part is a script; only the judgement is a skill.

> The numbers on this page (3 repeats, 4 weeks, 3 days, 90 days) are local operating thresholds of the author's fleet, not benchmarks. They live in [`skill-vs-script.example.yaml`](skill-vs-script.example.yaml) so they can be changed in one place.

## The yardstick, in one line
**Judgement needed: skill. Same steps, done 3 times with the same result: script. Both: hybrid.**

## Comparison matrix
| | **Script** (zero model calls) | **Skill** (LLM judgement) | **Hybrid** (script detects, skill judges) |
|---|---|---|---|
| Right when | Every step is fixed if/then; no wording or choice | Each run needs a choice, wording, or adapting to context | A fixed measurement feeds a rare decision |
| Typical work | Count, measure, compare to a threshold, copy, collect, inventory, check a cap | Draft a report, pick between options, interpret an anomaly, talk to the owner | Weekly cap check, then judge only the breaches; collect a digest, then summarise it |
| Cost per run | No model tokens (the scheduler and the script only) | Tokens on every read and every run | Script cost every run; tokens **only when a threshold trips** |
| Determinism | Same result every time | Varies | Detection is deterministic; the verdict is not |
| Failure mode | Silent wrong answer if the rule was never really fixed | Drift, bloat, overlapping skills | A threshold nobody tuned (too noisy or too quiet) |
| Upkeep | Idempotence, timeout, retention, a reader for its output | Lint, caps, merge or archive | Both, plus one review of the hand-off point |
| Who may change it | [script-steward](../governance/FOUNDATION-TEAM.md) reviews; lifecycle-steward registers | rules-steward records and prunes | Both, each for its half |

## Routing decision tree
```mermaid
flowchart TD
  START(["A task repeats or a request says<br/>'make this a skill' or 'script this'"]) --> ONCE{"Will it recur?"}
  ONCE -->|"no: one-off"| ADHOC["Do it ad hoc.<br/>Build nothing; write a one-line lesson at most"]
  ONCE -->|yes| FIXED{"Can every step be written as<br/>fixed if/then, with no wording or choice?"}
  FIXED -->|yes| SIDE{"Side effects?<br/>send, delete, pay, permissions, new secret"}
  SIDE -->|no| SCRIPT["SCRIPT<br/>measure-only, idempotent, timeout, dry-run"]
  SIDE -->|yes| GATED["SCRIPT behind a gate<br/>dry-run + script-steward review + approval gate<br/>(security-steward if outward-facing)"]
  FIXED -->|no| PART{"Is there a fixed, measurable part?<br/>detect, count, collect, compare"}
  PART -->|yes| HYBRID["HYBRID<br/>script runs and measures;<br/>skill judges only on anomaly or threshold"]
  PART -->|no| SKILL["SKILL<br/>keep it short; re-check when it stabilises"]
  SKILL --> REPEAT{"Same steps and result<br/>3+ times?"}
  REPEAT -->|yes| PART
  REPEAT -->|no| KEEP["Stay a skill"]
  SCRIPT & GATED & HYBRID --> SCHED{"Runs on a schedule?"}
  SCHED -->|yes| REG["Register in the scheduler registry<br/>(lifecycle-steward), with an owner row<br/>and a failure notice"]
  SCHED -->|no| RUN["Run on demand from the skill"]
```

The test, in the order it is applied:
1. Can every step be written as fixed if/then with no wording or choice? Yes: script.
2. Has it been done 3 or more times with identical steps and results? Yes: script, or move that part to a script.
3. Otherwise: skill. Re-check when it stabilises.

## Routing between roles
The request words ("make a skill", "make a script") are not trusted; the task is classified, then handed to the owning steward. One short routing message, no acknowledgements; the owner hears only the final destination.

| Request arrives as | Task is actually | Route |
|---|---|---|
| "Make it a skill" | mechanical | script-steward (and the lifecycle-steward if it is scheduled) |
| "Make it a script" | mechanical | script-steward follows its playbook; lifecycle-steward only if scheduled |
| "Make it a script" | needs judgement | rules-steward (skill) |
| Either, and the two stewards disagree | unclear | **lifecycle-steward decides**, because it owns the scheduler registry and the "script fixed repeats first" rule |

After the decision: a skill goes to rules-steward for authoring, lint and recording; a script is built by the requesting role following the script playbook (or by script-steward on request), reviewed by script-steward for quality and registry fit **before it goes live**, and, if scheduled, registered by lifecycle-steward.

## Lifecycle of a repeated task
```mermaid
flowchart LR
  A["Ad-hoc prompt"] --> B["One-line lesson<br/>(failure → fix)"]
  B -->|"same lesson 3 times"| C["Skill step or skill<br/>rules-steward records"]
  C -->|"steps stable, same result 3 times"| D["Script-ification candidate<br/>proposed, not self-approved"]
  D --> E["Built in a dev area<br/>lint + secret scan + dry-run"]
  E --> F["Side-by-side trial<br/>observe-only, original stays authoritative<br/>3+ days"]
  F -->|"matches the original"| G["Registered zero-model-call job<br/>owner row + failure notice + rollback line"]
  G -->|"no reader 4 weeks<br/>or failing 3 days"| H["Retired or fixed<br/>output expires"]
  F -->|"differs"| C
```
Each arrow has an owner and an artifact:
| Step | Owner | Artifact |
|---|---|---|
| Lesson recorded | the agent that hit the failure | one line in its lessons file |
| Skill created or merged | rules-steward | skill ledger row, lint result |
| Candidate flagged | any role may propose; script-steward or lifecycle-steward confirms | candidate note with the 3 comparable runs |
| Build and checks | script-steward (or proposing role, per playbook) | lint output, secret-scan result, dry-run output |
| Side-by-side trial | lifecycle-steward | trial note; the original routine keeps running and stays authoritative |
| Cutover | lifecycle-steward; owner only if the owner's view changes | cutover line, rollback one-liner |
| Retirement | lifecycle-steward (job), rules-steward (skill) | job inventory row, "replaced by" pointer |

A skill whose fixed part has moved into a script is **shortened**, not left to grow: the skill keeps only "run S, then judge the output".

## Examples (generic)
| Task | Verdict | Why |
|---|---|---|
| Count chat-log entries per agent daily and raise a re-read or handover signal at fixed thresholds | Script | Pure counting against fixed numbers |
| Weekly check that always-read files are under their caps | Script | Measure and compare |
| Collect a weekly digest of notices into one file | Script (collection) then skill (reading) | Collection is fixed; summarising is not |
| Decide whether a breached cap means "trim" or "raise the cap" | Hybrid | Script reports breaches; skill judges only those |
| Write the short report the owner reads | Skill | Wording and prioritisation |
| Detect that a handover lock has not moved for 30+ minutes, then decide what to do | Hybrid | Script detects and wakes exactly one agent; the agent judges |
| Reconcile two roles that disagree about a rule | Skill | Choice and context |
| Copy yesterday's output file to the next stage | Script | Fixed steps. Add a same-day "missing" detector that runs after it |
| A one-time data migration | Neither | Runs once; do it by hand and keep the log |

## Anti-patterns
**Do not turn into a script**
- Anything that needs wording, prioritisation or a choice each time. A script that "decides" by pattern-matching is judgement hidden in code.
- One-offs. A script nobody runs twice is cost without return.
- Messages to the owner or to other agents, and anything that wakes an agent without an explicit allowance. Scripts write files; they do not talk.
- Deletion, spending or outward sends without a dry-run and an approval gate.
- Work whose thresholds nobody has measured yet. Do not invent numbers to make something scriptable; run it as a skill and collect the data first.

**Do not leave burning tokens as a skill**
- Daily counts, cap checks, inventories, copies, "is X still running?" polls. These are fixed repeats; every read of the skill is wasted tokens.
- Waking an operating agent just to ask whether it is fine. Use a script that reads a coarse signal (a file, a lock, a counter).
- A skill that re-explains steps a script already performs. Shorten it to "run S, judge the output".

**Script hygiene mistakes**
- Reporting success when the measurement failed. A failed measure is `unverified`, and it outranks every other verdict.
- Append-on-retry output, editing the running copy in place, keeping `.bak` copies instead of version history.
- Installing dependencies at run time, or embedding credentials in code.
- Hand-maintaining a second inventory. The registry is generated from script headers and manifests.
- Silencing a lint rule without a written reason.

## What a script must declare
Every scheduled script carries a small header and passes the same checks (details in [zero-token-scheduler](../zero-token-scheduler/README.md)):
- **Declared**: owner role, side effects, lock, timeout, dry-run support, next review date.
- **Behaves**: idempotent (a second run gives the same result); bounded (timeout, retention); read-only measuring unless the header says otherwise; exit codes from a fixed set.
- **Checked before going live**: syntax and lint, secret scan (findings reported by location only), registry pick-up. In the first weeks the lint is *report-only*, so the team can learn the false-positive rate before anything blocks.
- **Failure**: a report line for the owning role, not a model wake-up.

## Enforcement, stated honestly
| Control | Enforcement |
|---|---|
| Scheduler runs only registered jobs, with lock and timeout from the runner | `technically_enforced` |
| Lint, secret scan, header check | `technically_enforced` as a report; blocking only after the trial window |
| Registry generated from headers, not hand-written | `technically_enforced` for the generator; `prompt_only` against a hand-made list |
| "Deploy to the live area only through version control with review" | `prompt_only` today; a target rule until the live area is a repository |
| Script-steward verdict cannot unblock a failing lint | `owner_mediated` (waivers are time-boxed and recorded with an expiry) |
| Skill-versus-script routing | `prompt_only` (skills describe it); disagreements escalate to the lifecycle-steward |

## Related
- [Multi-layer metabolism](MULTI-LAYER-METABOLISM.md): where this gate sits among the four layers.
- [Foundation team](../governance/FOUNDATION-TEAM.md): who applies it and how they check each other.
- [Zero-token scheduler](../zero-token-scheduler/README.md) and its [worked case](../zero-token-scheduler/CASE-weekly-digest.md).
- [Skill authoring](../skills/skill-authoring/SKILL.md) and the [zero-token-scheduler skill](../skills/zero-token-scheduler/SKILL.md).
