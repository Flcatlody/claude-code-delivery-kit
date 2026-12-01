---
name: session-start
description: "Orient a new or resumed task using the current checkout, the goal and only relevant context."
---

# session-start

The SessionStart hook supplies this skill and a live checkout summary. Apply
the [shared rules](../../../ai-governance/RULES.md) imported by CLAUDE.md; read
them only if missing or changed. Do not invoke this skill again when it is loaded.

Resume from the actual goal/issue and branch. Before writing, verify ownership
and refresh stale Git state; use [Git workflow](../../../ai-governance/GIT-WORKFLOW.md).
Run `git worktree list` when selecting or checking a workspace, not as a census
for each task. Load only the relevant safety/procedure; do not read credentials
or sweep memory at startup. A read-only query needs its artifact and live evidence.

The periodic memory log, when configured, is historical. If it reports a failure,
first run the current `scripts/py/check_memory_store.py`; repair on exit 1 or use
`archive-memory` on exit 3 ([memory policy](../../../ai-governance/MEMORY-POLICY.md#goal-close)).
