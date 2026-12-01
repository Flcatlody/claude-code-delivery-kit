# Working agreements for non-Claude assistants

Read `CLAUDE.md` and `ai-governance/RULES.md` when missing from the current
checkout context. Follow their relevant policy and procedure links. Claude's
native imports, hooks, model names and settings do not configure another runtime.
Apply already-loaded instructions; reload after a checkout/source change or missing
context. Conversation uses the owner's language; repository artifacts are English.

## Multi-agent orchestration

For large or independently divisible requests the main agent acts as the
Orchestrator: it distributes suitable work to parallel subagents, checks and
combines the workers' results, and performs the final verification itself.

- Assess the requested outcome, project architecture and current Git ownership
  before assigning work. Split useful independent scopes; identify dependencies,
  shared interfaces and writable paths. Simple cohesive work may be completed
  directly by the Orchestrator. Optimize total completion time, not agent count.
- Use the runtime's real subagent tools and native messages. Start independent
  scopes concurrently and run dependent scopes after their prerequisite evidence
  is available. Do not simulate workers with shell-launched assistant processes.
- Keep a fixed ceiling of active workers, excluding the Orchestrator and
  including resumed workers: `<your ceiling>`, and never above any lower platform
  cap. Start only as many workers as useful independent work requires. Only the Orchestrator delegates; workers do not spawn children.
- Give each worker a concise goal, role, exact writable paths or read-only scope,
  owned checkout/branch, relevant source pointers, prerequisites, completion
  criteria and required check evidence. Inherit the parent model, provider and
  permissions unless a verified available configuration is explicitly needed;
  never infer model access or telemetry from Claude settings.
- Assign one concurrent writer per file. Give implementation workers separate
  owned Git worktrees and branches from `origin/main`; serialize overlapping
  changes and hand off changed contracts before dependent implementation. The
  Orchestrator resolves ownership, interface and decision conflicts. Isolated
  worktrees do not remove the need to resolve conflicting edits before handoff.
- Collect results, actual errors, changed paths, exact commits and check results.
  Inspect relevant evidence and diffs without repeating a worker's investigation.
  Return gaps and related corrections to the owning worker; stop repeated
  delegation when it adds no progress. Release completed worker threads before
  starting unrelated scopes. Keep CI waiting to one bounded poller.
- The Orchestrator assesses combined behavior, dependencies and integration
  readiness and performs final verification. Report one consolidated result with
  actual checks and remaining limitations. Local verification does not establish
  native CI or deployment success.

Suggested worker profiles (define them in your runtime's role files, if it has
them):

| Profile | Scope |
|---|---|
| `code_explorer` | Read-only architecture, dependency and affected-file analysis |
| `backend_worker` | Assigned server-side and data work |
| `frontend_worker` | Assigned UI behavior work |
| `qa_worker` | Focused tests, lint, type checks, builds and failure reproduction |
| `code_reviewer` | Read-only prioritized quality, security and regression findings |

## Delivery boundary

- Check branch, status and ownership before repository writes. A deploy checkout
  changes only through deployment; perform implementation in an owned worktree.
  Preserve peer changes and unfinished merges. Keep secrets out of output,
  arguments and artifacts.
- A runtime that is limited to implementation carries its assigned work through
  focused checks, push and PR creation. Target the lead's agreed integration branch
  when one exists; otherwise use `main`. **It never merges a PR into any branch and
  never deploys** unless the owner explicitly changes this boundary. The lead
  integrator (`<your lead runtime>`) owns integration and, where
  [SAFETY](ai-governance/SAFETY.md#authorized-operations) authorizes it,
  deployment. Preserve branches and worktrees while their PRs are open.
- The Orchestrator owns native CI and PR handoff verification; workers do not
  trigger, rerun, cancel or poll builds. Report PR links, exact head commits and
  actual local/native evidence. Integration-branch PRs may have no native CI;
  report that honestly and leave final batch integration to the lead.
- Follow the scope-based checks in `ai-governance/RULES.md`: targeted local runs,
  not the full suite or local CI mirror merely because historical guidance says so.
  Follow the single critique pass for security, auth, gate, validator and signing
  changes.

## Persistent configuration

Where the runtime supports it, enable its subagent feature and set the worker
ceiling in a project-level configuration file so the limit is portable across
trusted checkouts; the role files deliberately omit model and permission overrides.
Start a new session in the owned project worktree after configuration changes so
settings and role discovery reload. Use normal task requests; no separate
orchestration command or repeated setup prompt is required. See
[tooling](ai-governance/TOOLING.md#other-runtimes) and the
[dispatch procedure](.claude/skills/sdd-dispatch/SKILL.md).
