# Governance sources

[CLAUDE.md](../CLAUDE.md) routes assistants to [RULES.md](RULES.md), the core.
[SAFETY.md](SAFETY.md) lists the operations the owner authorizes (none by default)
and holds engineering invariants per product surface;
[GIT-WORKFLOW.md](GIT-WORKFLOW.md) describes delivery; [AUTOMATION.md](AUTOMATION.md)
maps the automated controls (CI, architecture tests, branch protection) and how to
read their evidence. [TOOLING.md](TOOLING.md) says which skill, plugin, agent or hook
serves which task and what the tracked settings enable.

Your forge holds work and delivery evidence. Git and CI hold implementation and test
results. Shared policy applies to every assistant runtime; runtime-specific hooks,
plugins, roles and settings describe only the runtime that provides them. The only
project-registered Claude Code hook is the SessionStart loader. It does not establish
that another runtime loaded the same context.

Issue, PR and review templates under [templates/](templates/) are optional drafting
aids. A design record is useful for a substantial programme, not required on each
task. Existing records, reviews and archived plans remain historical evidence; do not
load them indiscriminately or treat their old process directives as current authority.

[MEMORY-POLICY.md](MEMORY-POLICY.md) governs operational lessons, the goal-close
memory check and consolidation; [SKILL-POLICY.md](SKILL-POLICY.md) governs when and
how procedures become skills.

The implementation discipline in RULES selectively adapts ideas from the public
`andrej-karpathy-skills` CLAUDE.md: visible material assumptions, simple solutions,
scoped edits and observable checks. This kit retains autonomous routine decisions,
risk-based verification and its safety/delivery rules; the reference adds no approval
or planning stage. See [NOTICE.md](../NOTICE.md).
