# Devices: planners and workers

## Principles (in production)
1. **Planners vs workers.** The agents (Grok Bots) run in a small shared cloud workspace and do planning, research, and record-keeping. Heavy or token-inefficient work goes to worker machines and tools: coding agents on a desktop computer, an always-on assistant on a Mac, and browser AIs used one-off for deep research or review.
2. **One-way, auditable links.** Computers are reached over a private network with a documented command wrapper. Scripted runs are idempotent. An "unreachable" computer has a defined recovery skill, and an agent stops and raises a flag instead of improvising.
3. **Queues, not collisions.** Requests to a shared worker agent go through a ledger plus lock, one at a time.
4. **Least surprise.** No agent installs software or changes device settings without the owner's OK; permission clicks that only the owner can give are separated from everything else the agent then does by script.
5. **Isolation for experiments.** Experimental clients run with a separate home directory and the default sandbox; sandbox-weakening flags are not allowed.

Hostnames, usernames, and addresses are intentionally omitted from this repository.
