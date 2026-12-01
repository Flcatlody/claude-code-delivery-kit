# Skills, plugins, agents and hooks

Read with [RULES.md](RULES.md). Tools serve the goal; none of them adds authority,
an approval gate or a mandatory stage. Project skills under `.claude/skills/` own
project procedures; plugin skills are general helpers and never override
[RULES.md](RULES.md), [GIT-WORKFLOW.md](GIT-WORKFLOW.md) or [SAFETY.md](SAFETY.md).
The Claude Code configuration sections describe only that runtime. Other runtimes
use available equivalents, read missing shared rules explicitly and obey their own
platform limits. Claude settings do not configure them.

## Permissions and hooks

Claude Code does not let a settings file inside a repository grant
`bypassPermissions` (or `auto`), so a tracked `.claude/settings.json` carries no
`defaultMode`; a value there would be ignored. Choose the permission mode in the
operator's user settings. [RULES.md](RULES.md) still governs what the work does.

The kit registers one project hook. Registration alone does not prove a particular
session executed it:

| Hook | Source | What it does |
|---|---|---|
| `SessionStart` | project: `scripts/sh/claude-session-start.sh` | Loads the [session-start](../.claude/skills/session-start/SKILL.md) skill and the live entry probes (branch, bounded status sample, worktree count, optional historical memory-check result) into every new, resumed, cleared or compacted session. No command needed. |

The script is read-only, always exits 0 and bounds its own runtime and output; its
test (`scripts/tests/test-claude-session-start.sh`) covers the failure fallbacks.
Plugins can add their own SessionStart hooks (the `superpowers` plugin loads its
`using-superpowers` skill); a tracked settings file does not register them.

Consider disabling plugins whose hooks interrupt edits, turn ends, commits and
pushes with automatic reviews, or that write session progress into the repository:
security review stays the explicit critique pass that
[RULES.md](RULES.md#verification-and-completion) requires, and checkpoints go to
the [handoff](../.claude/skills/handoff/SKILL.md) skill and forge comments. Also
prefer one browser tool stack, and check `/context` in a normal session before
changing tool loading: current Claude defers MCP definitions by default, and large
result bodies still need source-side filtering.

A structural test can freeze the hook registration, the absence of a repository
`defaultMode` and the plugin enablement map, so a change to any of them is
deliberate and updates this page in the same PR.

## Runtime token controls

The tracked `.claude/settings.json` pins these controls, which the operator can
mirror in `~/.claude/settings.json` so older worktrees get the same defaults:

| Setting | Value | Effect |
|---|---|---|
| `autoCompactWindow` | `200000` | Manager and inherited built-in/plugin/fork windows; project scope overrides a lower-priority user model window |
| `ultracode` | `false` | No automatic dynamic Workflow orchestration |
| `env.CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS` | `"4"` | Native cap on new Agent-tool launches while four workers run |
| `env.CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` | `"1"` | Workers cannot spawn another layer of workers |
| `env.BASH_MAX_OUTPUT_LENGTH` | `"20000"` | Backstop: caps one shell result at 20k characters |
| `env.CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS` | `"12000"` | Backstop: caps one file read at 12k tokens |

Every project role pins `autoCompactWindow: 160000`. The two output caps are
backstops, not substitutes for the bounded commands in
[RULES](RULES.md#context-and-tool-use). Keep the manager at 200k and project
workers at 160k during normal operation. When workers already compact frequently,
address repeated reads and continuation quality before reducing their windows
further.

These are resource controls, not permission prompts or hooks. The lead also keeps
resumes and explicitly requested Workflow stages within four active workers:
Claude Code does not enforce its Agent concurrency cap on resumes, user-started
forks, Workflows or agent teams, and Ultracode exempts sessions from that cap.
There is no native lifetime-total agent cap. Do not use those paths to evade the
resource bounds. A Workflow still needs an explicit request from the owner for the
current goal.

Role-level `autoCompactWindow` needs a recent Claude Code version; older versions
ignore the field. Explicit CLI/environment overrides or higher-priority
local/managed settings can change the effective window; inspect those when runtime
evidence disagrees. Restart existing sessions after applying these controls so
their startup configuration and instructions reload. No billable probe is needed to
validate JSON and role declarations; observe real compaction and delegation in the
next requested task. When a temporary increase of the worker limit ends, restore the
normal four-worker limit in the affected user and local overrides too: back up
those files, preserve unrelated settings and read back the resulting values;
changing the tracked default alone does not remove a higher-priority override. A
settings-file readback does not prove an existing session reloaded it.

Disable optional next-prompt suggestions in user settings if you want to avoid the
separate model requests they make; this does not lower task reasoning or
verification. Keep a short (five-minute) subagent prompt-cache TTL unless a
measured workload justifies a longer one: one-hour writes cost more, and a longer
TTL does not preserve the conversation cache when compaction rewrites its history.
Correct redundant reads and context churn before changing the TTL. See the
[usage investigation notes](../.claude/skills/sdd-dispatch/reference/token-usage.md).

## Claude code intelligence

Use the official language-server plugins for your languages through operator local
settings. Their server binaries are separate user-prefix installations; tracked
plugin defaults and permission mode are unchanged. Roles that read or edit code
allow `LSP` alongside their existing tools. A UI review role may allow `ToolSearch`
while retaining its explicit browser-tool list; search operates within that allowed
pool. Type and behavior checks remain with their owner.

Use symbol navigation for definitions/references and diagnostics for early edit
feedback. Verify the server's project environment before trusting its findings;
LSP does not replace focused behavior checks or exact-candidate native CI. The
TypeScript plugin covers JS/TS, not `.vue`; verify Vue and cloud-session support
separately. Keep bounded text search as the fallback. Installation, recovery and
normal-session verification are in the
[code-intelligence procedure](../.claude/skills/sdd-dispatch/reference/code-intelligence.md).

## Other runtimes

[AGENTS.md](../AGENTS.md) is the entry point for assistants other than Claude Code.
Model, provider and permissions inherit the verified parent configuration; role
files, where a runtime has them, pin none of those. Configuration acceptance and
role discovery do not prove runtime execution: use native subagent results for
that.

## Superpowers with this governance

The `superpowers` plugin is optional. If you enable it, use relevant capabilities
without reloading an already-present skill or adopting its entire pipeline. For
example, pick the needed project role; a multi-explorer/multi-architect/reviewer
sequence is not a default workflow. Where a superpowers skill and a project rule
describe the same step, the project rule decides how the step is done:

| Superpowers skill | How it applies here |
|---|---|
| `systematic-debugging`, `test-driven-development`, `verification-before-completion` | Use the relevant technique when it helps; do not add a compulsory invocation or test cycle for a simple edit. Tests follow [RULES](RULES.md#verification-and-completion); completion claims cite real evidence. |
| `brainstorming` | Use it to shape a design. Decide sensible design defaults yourself and ask only when the goal is genuinely ambiguous; it does not widen what [SAFETY](SAFETY.md#authorized-operations) authorizes ([RULES](RULES.md#authority-and-autonomy)). |
| `writing-plans`, `executing-plans` | Use them for large goals. Plans are working notes; the forge's issues stay the tracker, with no second task list in the repository. |
| `dispatching-parallel-agents`, `subagent-driven-development` | Use them through [sdd-dispatch](../.claude/skills/sdd-dispatch/SKILL.md): its role, model and effort table, one lead integrator, and no extra per-task or per-finding verification stage beyond the critique pass RULES requires. |
| `requesting-code-review`, `receiving-code-review` | Use them for the critique pass (`code-reviewer` agent) and for acting on its findings. |
| `using-git-worktrees`, `finishing-a-development-branch` | Follow [GIT-WORKFLOW](GIT-WORKFLOW.md): worktrees from `origin/main`, finish with a PR and exact-candidate CI; never merge locally into `main`, and only the lead integrator merges and deploys, where SAFETY authorizes it. |
| `writing-skills` | Together with `skill-creator` and [SKILL-POLICY](SKILL-POLICY.md). |

## Which tool for which task

| Task | Use |
|---|---|
| Orient a session | `session-start` (automatic) |
| Select focused checks | [test-runner](../.claude/skills/test-runner/SKILL.md), then only its relevant recipe |
| Diagnose the local CI mirror | [verify-gate](../.claude/skills/verify-gate/SKILL.md), only when the goal needs that surface |
| Delegate | [sdd-dispatch](../.claude/skills/sdd-dispatch/SKILL.md) and the project agents; a Workflow only when the owner opts in |
| Find files, symbols, facts | `scanner` agent (cheap); built-in `Explore` with `model: "sonnet"` |
| Design a cross-module feature | `Plan` when design work helps; choose the implementation role by the [dispatch criteria](../.claude/skills/sdd-dispatch/SKILL.md#model-and-effort), not module count; record the decision in the issue |
| Backend code | [python-fastapi-patterns](../.claude/skills/python-fastapi-patterns/SKILL.md) (replace with your own stack's patterns) |
| Frontend code | [vue-patterns](../.claude/skills/vue-patterns/SKILL.md) (replace with your own stack's patterns) |
| Browser verification | `ui-reviewer` agent (browser plugin tools) |
| Review | `code-reviewer` agent for the required critique pass; [adversarial-review](../.claude/skills/adversarial-review/SKILL.md) for a concrete design decision |
| Boundary and failure cases | `edge-case-analyzer` agent |
| Design or scope record | [contract](../.claude/skills/contract/SKILL.md) |
| Governance upkeep | `skill-creator` with [SKILL-POLICY](SKILL-POLICY.md); [archive-memory](../.claude/skills/archive-memory/SKILL.md) |
| Checkpoint long work | [handoff](../.claude/skills/handoff/SKILL.md); forge comments |

`loop` and `schedule` do not run production operations; CI waits use
`run_in_background` or Monitor.

## Model and effort for plugin and built-in agents

Plugin and built-in agents run on their own definition, or on Opus at the
session's effort when they have none. They inherit the launching session's
auto-compact window, pinned at 200k by project settings; project roles pin
`autoCompactWindow: 160000` themselves. Pass `model` and, on non-fork calls,
`effort` deliberately (low for scans, medium for routine work, high for
complex/security work on Opus), following the
[sdd-dispatch table](../.claude/skills/sdd-dispatch/SKILL.md#model-and-effort):

| Agent | Model |
|---|---|
| `Explore` | Sonnet 5.5 |
| `Plan` for cross-module, auth/tenancy or signing designs | Opus 5.5 |
