# Role playbooks (lifecycle core)

Six short playbooks, one per lifecycle-related foundation duty. Each has YAML front matter (`name`, `does`, `does_not`, `writes`, `escalate_to_owner`, `enforcement`) and the sections Purpose, Loop, Invariants, Production pitfalls and invariants, Interfaces. Each stays under 1,200 estimated tokens:

```
python3 lifecycle-starter/check_token_caps.py --caps lifecycle-starter/examples/role_playbook_caps.json --root lifecycle-starter
```

## Mapping (so nothing contradicts)
| Playbook | Name in [FOUNDATION-TEAM.md](../../governance/FOUNDATION-TEAM.md) | [roles.yaml](../roles.yaml) split_mode key | Compact mode (5 to 10 bots) |
|---|---|---|---|
| [registry-steward](registry-steward.md) | registry-steward | `registry_steward` | held by the one `steward` |
| [lifecycle-monitor](lifecycle-monitor.md) | lifecycle-steward (counting and nudges) | `lifecycle_monitor` | held by the one `steward` |
| [handover-coordinator](handover-coordinator.md) | lifecycle-steward (handover execution) | `handover_coordinator` | held by the one `steward` |
| [rule-skill-curator](rule-skill-curator.md) | rules-steward | `rule_cap_steward` | held by the one `steward` |
| [host-custodian](host-custodian.md) | cleanup steward (adjacent role: the only one that deletes workspace files, after the owner's OK) | `host_custodian` | the `steward` measures and proposes; the owner approves every delete |
| [security-auditor](security-auditor.md) | security-steward | `security_auditor` | the owner runs the scanner and reviews, until anything sends outside or holds credentials |

Not covered here: script-steward and read-only-health-dock (see the foundation team page).

## Enforcement labels
`technically_enforced` only where a script in this repository blocks it (exit code 1 or 2) or never contains the code path (no script here writes, deletes or uses the network). `owner_mediated` = a person approves. `prompt_only` = the agent is trusted to follow it; nothing here prevents a violation.

Related skills: [agent-naming](../../skills/agent-naming/SKILL.md), [skill-or-script](../../skills/skill-or-script/SKILL.md), [host-hygiene](../../skills/host-hygiene/SKILL.md), [agent-handover](../../skills/agent-handover/SKILL.md).
