# Your project

Claude Code loads the shared working rules through this native import:

@ai-governance/RULES.md

Other runtimes must read `ai-governance/RULES.md` explicitly when it is missing
from context; this import and the Claude SessionStart hook are not evidence that
they ran there. Apply loaded rules without another Read/Skill call. Reload only
after a source/checkout change or missing context. The Claude hook supplies the
`session-start` skill and a short live checkout summary; otherwise use that skill
for orientation when needed. Load only the relevant sections of the sources below.

| Need | Source |
|---|---|
| Worktree, PR, merge, deployment or cleanup | [Git workflow](ai-governance/GIT-WORKFLOW.md) |
| Tests/DB, migrations, auth/tenancy/audit, release, frontend, operations, or which operations are authorized | [Engineering safety](ai-governance/SAFETY.md) |
| CI, branch protection or another automated control | [Automation map](ai-governance/AUTOMATION.md) |
| Operational lesson or memory maintenance | [Memory policy](ai-governance/MEMORY-POLICY.md) |
| Task procedure (tests, delivery, review, handoff) | Relevant `.claude/skills/` skill |
| Creating or updating a skill | [Skill policy](ai-governance/SKILL-POLICY.md) |
| Which skill, plugin, agent or hook to use | [Tooling](ai-governance/TOOLING.md) |

Describe your stack here in two or three lines: languages, frameworks, where
source and tests live, and the commands that run them. Keep this file short; it
is loaded into every session.

Read branch, status and diff from Git; issues, PRs and builds from your forge;
service/deployment state from the running system. Useful entry probes are
`git branch --show-current`, `git status --porcelain` and `git worktree list`.

Historical design records and reviews are optional background; they do not
supply current policy or current task state.
