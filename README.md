# Claude Code delivery kit

A template of working rules, agent roles, skills and scripts for running
[Claude Code](https://claude.com/claude-code) as a disciplined delivery team on a
real codebase: one lead integrator, bounded workers in their own worktrees,
exact-candidate CI before merge, and explicit evidence rules. Merge it into a
repository, replace the placeholders, and keep what fits.

## Origin

This kit was extracted and sanitized from a private production codebase (MetuRMM)
developed with Claude Code since its Git adoption in June 2026. That codebase has
12,223 commits, 2,444 merged pull requests, about 58,000 automated tests and more
than 14,000 CI builds. Those numbers describe the project the method was used on;
they are not benchmarks of this kit, and no product source is included here.

## What is in it

```
CLAUDE.md                     entry point; imports the shared rules
AGENTS.md                     the same routing for other agent runtimes
NOTICE.md                     attribution for adapted material
.gitignore.example            ignore rules to append to your own .gitignore
.claude/settings.json         worker ceiling, output caps, SessionStart hook
.claude/agents/               six roles with model and effort set per role
.claude/skills/               procedures loaded on demand (see below)
ai-governance/RULES.md        the core rules: authority, evidence, workspace,
                              subagents, verification, failure handling
ai-governance/GIT-WORKFLOW.md owned worktrees, integration branch, batch PR, CI
ai-governance/SAFETY.md       authorized operations (empty) and per-surface
                              safety invariants (fill in your own)
ai-governance/AUTOMATION.md   map of automated controls and how to read them
ai-governance/TOOLING.md      which skill, agent, plugin or hook serves which task
ai-governance/MEMORY-POLICY.md, SKILL-POLICY.md   how lessons and procedures are kept
ai-governance/templates/      optional issue, PR, review and design-record drafts
scripts/py/check_memory_store.py   size and integrity check for the memory store
scripts/sh/claude-session-start.sh SessionStart hook: skill text plus live checkout facts
scripts/tests/                tests for both scripts
```

Skills: `session-start`, `sdd-dispatch` (lead and worker orchestration, the
role/model/effort table, token and code-intelligence guidance), `test-runner`,
`verify-gate`, `adversarial-review`, `handoff`, `archive-memory`, `contract`, and
two stack examples (`python-fastapi-patterns`, `vue-patterns`) to replace with
your own.

## The method in short

- The lead plans, delegates and integrates; workers implement, in their own
  worktrees, and stop at a pull request against the lead's integration branch.
  The worker ceiling is four, and only the lead delegates.
- Autonomy is opt-in. By default an agent implements, verifies and opens a pull
  request. Merging to the main branch, deploying, production or shared-service
  operations, signing and other privileged steps happen only when you list them in
  the "Authorized operations" table of `ai-governance/SAFETY.md` (empty as
  shipped) or say so in the conversation.
- Roles carry a fixed model and effort: cheap scanning, a routine implementer,
  a deeper implementer for risky work, and separate reviewers.
- Required CI runs on the exact merge candidate. Local checks are evidence, not a
  substitute. Security-sensitive changes get one critique pass before merge.
- Verify after every write, reconcile an uncertain outcome before retrying, and
  report skipped checks as skipped.
- Memory holds only reusable, non-derivable lessons, with a size-checked store;
  repeatable procedures become skills.

## Adopt it

1. Merge the tree into your repository root rather than overwriting what is
   there. Add `.claude/`, `ai-governance/`, `scripts/` and the kit's `CLAUDE.md`
   and `AGENTS.md` content to any files you already have (an existing `CLAUDE.md`
   keeps its content and gains the `@ai-governance/RULES.md` import). Append
   `.gitignore.example` to your own `.gitignore` instead of replacing it.
2. Edit `CLAUDE.md`: name your stack and the commands that run it. Fill the
   `<...>` placeholders in `ai-governance/SAFETY.md` and `AUTOMATION.md` with your
   own invariants and CI jobs; delete rows that do not apply. Leave the
   "Authorized operations" table in `SAFETY.md` empty until you decide which
   merges, deployments or other privileged steps an agent may take alone.
3. Check the agent frontmatter in `.claude/agents/` against the models your plan
   offers, and adjust model, effort and the worker ceiling in
   `.claude/settings.json`. If you already have a `.claude/settings.json`, merge
   its `env` entries, `hooks` and other keys with the kit's rather than replacing
   it.
4. Replace `python-fastapi-patterns` and `vue-patterns` with patterns for your own
   stack, or delete them and their row in `ai-governance/TOOLING.md`.
5. Point `test-runner` and `verify-gate` at your own test wrapper and local CI
   mirror; the skills describe the pattern, not a command you have.
6. Make the hook scripts executable (`chmod +x scripts/sh/*.sh scripts/py/*.py`).

## Checks

```
python3 scripts/tests/test_check_memory_store.py
bash scripts/tests/test-claude-session-start.sh
```

The first covers the memory checker (exit 0 clean, 1 errors in an existing store,
2 usage or no such store directory, 3 consolidation needed). The second runs the
SessionStart hook against throwaway repositories.

Run the checker itself with `python3 scripts/py/check_memory_store.py` from any
directory of the project: it finds the store of the enclosing Git repository's
main checkout (`~/.claude/projects/<slug>/memory`, the same directory from a
linked worktree). A project with no memory store yet exits 2 ("no such store
directory"); pass `--store PATH` to check another location.

## License

MIT, see [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md).
