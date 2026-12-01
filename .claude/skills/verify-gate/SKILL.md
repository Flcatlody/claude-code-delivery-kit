---
name: verify-gate
description: "Run the local CI mirror selected by the actual change surface and report its real limits."
---

# verify-gate

This skill describes a pattern: a local mirror of your CI that derives its jobs
from the real pipeline definition and its tests from the actual diff. Write one
for your project (`<your verify-gate script>`) and point this skill at it. The
mirror should print the selection with a `--dry-run` flag before a costly run;
unresolved selection falls back to full coverage, and explicit flags (for example
`--all` or a job list) broaden it.

Apply [test safety](../../../ai-governance/SAFETY.md#tests-and-databases) before
backend execution. Keep namespace exclusion and checkout identity intact; do not
bypass the interlock or run suites concurrently with delegated shell-capable work
in the same checkout. Resolve missing worktree tools through the project's
interpreter helper, not by switching the tested checkout.

The frontend mirror builds into scratch and checks served-output integrity. Never
replace it with a bare build into the served directory. Read the actual
script and pipeline behavior, not a static list of job names from a skill.

Diagnose failed checks, repair within scope, then rerun what the repair needs.
Report actual output and every skipped/unavailable check. A local mirror is not
native CI: required exact-candidate builds and, for security-sensitive changes,
the critique pass still precede merge under [Git workflow](../../../ai-governance/GIT-WORKFLOW.md).
