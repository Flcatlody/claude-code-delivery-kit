---
name: sdd-dispatch
description: "Delegate investigation, implementation and focused verification to subagents with precise ownership and evidence, within the worker ceiling and the role/model/effort table."
---

# sdd-dispatch

Apply the loaded [delegation rules](../../../ai-governance/RULES.md#subagents-workflows-and-token-use).
Keep the lead focused on coordination and evidence assessment. In Claude Code,
assign a small task to one worker, including its focused checks; split larger
work only into useful independent scopes and choose the role/model/effort from
the [table below](#model-and-effort). Claude keeps at most four active workers.
Other runtimes use their available delegation tools and actual platform limits;
the Claude table does not describe their models, effort or context windows.
Respect lower platform limits; only the lead delegates, and workers never spawn
children. An explicitly requested Workflow uses bounded scans and one combined
critique; never map individual findings to new verification workers.

Give the task its goal, exact writable paths, owned checkout, relevant source
pointers, dependencies, permitted checks, resource bounds and expected evidence.
State the observable acceptance condition. For multi-part implementation, first
connect a small behavior through the real screen/API/state path and verify it;
expand from that working slice. File creation alone is not a working outcome.
Choose focused checks for the changed behavior and its failure consequence;
an arbitrary time budget never justifies missing necessary evidence. Do not run
a broad local suite without a scope-based reason. Broad regression coverage is
CI's job: the PR candidate's native builds.
Read-only review needs an explicit scratch scope if it writes probes/screenshots.
Give every parallel delegate its own private scratch directory (`mktemp -d`, or a
named subdirectory), never a shared scratchpad: shared files there let delegates
overwrite each other's PR descriptions and stop each other's waiters.
A delegate stops only processes it started, by exact PID. `pkill -f` and `pgrep -f`
with a pattern that also appears in the caller's own command line match the caller.
Assign one writer to shared auth flows, migration chains and generated route/digest
registries. Serialize overlapping slices; parallelize reads and disjoint writes.
When one worker changes an interface another consumes, hand off the exact changed
fields/error codes and source pointers before dependent implementation; the
shared-component owner supplies the current commit, relevant props/events or
API contract, and one working use in the existing design note. Consumers read
that contract and example, inspecting internals for specific unresolved needs;
refresh the handoff when the interface changes. The consumer still verifies
affected callers. The parent retains delivery ownership. Do not delegate
Git HEAD mutation or shared-resource operations incidentally.

For Claude Code delivery with one or more subagents, the parent is the lead
integrator
([team work](../../../ai-governance/GIT-WORKFLOW.md#team-work-one-lead-integrator)):
each subagent gets its own worktree and branch, implements, runs its focused tests,
pushes and opens a PR against the lead's current integration branch, then reports the PR
number, head commit and results. Subagents never merge or deploy and do not wait for CI;
the lead merges the sub-PRs into the integration branch, runs the required builds once
per batch PR to `main` and, where [SAFETY](../../../ai-governance/SAFETY.md#authorized-operations)
authorizes it, merges it and deploys once; otherwise it stops at the verified batch PR.

A second runtime used only for implementation (for example another coding
assistant) stops at verified open PRs: owned worktrees and branches, the lead's
agreed integration branch (or `main`), pending branches and worktrees preserved.
The lead retains native CI and handoff verification; workers do not trigger, rerun,
cancel or poll builds. Start useful independent scopes in parallel, and dependent
scopes after their prerequisites are evidenced.

Workers diagnose and repair ordinary failures within their assignments until
their goals are met. The lead assesses returned evidence and relevant diffs,
then integrates; send gaps and corrections to the owning worker without
duplicating its investigation or adding a routine re-verification pass.
Resolve file/interface conflicts in the lead, serialize overlapping writers,
and release completed worker threads before unrelated assignments. End repeated
delegation when it adds no progress. The lead checks combined behavior and
returns one consolidated report with actual evidence and remaining limitations.
Record actual model/effort when available. Delegates coordinate through
the runtime's native agent messaging. The [assignment notes](../session-start/reference/subagent-contract.md)
are optional guidance, not a required verbatim prompt.

Claude project roles receive CLAUDE.md and its imported rules. Read them only when
missing or changed. Built-in Explore/Plan do not load that hierarchy at startup;
include the relevant authority, read/write and resource boundaries in their brief.
Do not omit CLAUDE.md to save tokens. Plugin skills already present in context
need no repeated Skill/Read invocation, and do not add mandatory review loops.

Keep context local to the scope: share a concise result and source pointers,
not entire issue-comment histories or transcripts. Resume the owning worker for
a related fix; give unrelated work a fresh worker rather than extending a large
conversation indefinitely. A new call with the same role is not a resume: use
the existing worker ID/message channel when supported. Claude's built-in
Explore/Plan are single-use; prefer a project role for work that needs continuation.
The worker cap is a ceiling, not a target. Split long scopes at verified behavior boundaries,
keeping related corrections with their owner. If progress turns into repeated
unchanged reads, identify the missing decision and next concrete edit instead
of restarting the whole investigation or stopping at an arbitrary time/token cap.
At a completed batch boundary, compact the manager's
stale coordination context while preserving issue/PR/head pointers and remaining work.
In continuation summaries, preserve verified decisions and the source sections
supporting them, the specific unresolved facts, and the next concrete edit or
check. Resume that work from the retained findings. If a source changed or a
needed fact is missing, reread only the relevant section; compaction alone is
not a reason to repeat the prior reading sequence. Keep these details in the
existing continuation context, without another tracker or hook.
Wait for CI in one background poller or Monitor and report state changes and the
final result, rather than making a new model turn for every unchanged status.
Fold checkpoint notes into the existing delivery report.

## Model and effort

The manager session runs on Claude Opus 5.5 at `xhigh`. For every subagent it
picks the role whose model and effort fit the task; each role declares them in
its `.claude/agents/<role>.md` frontmatter. Adjust the model names to those your
account can use; keep the shape of the table (cheap scans, a capable routine
implementer, a deeper model only for the listed risks).

| Task | Role | Model | Effort |
|---|---|---|---|
| Read-only search, inventory, file or reference map | `scanner` | Sonnet 5.5 | `low` |
| Implementation, CI fixes, docs and release mechanics; including routine multi-module work | `implementer` | Sonnet 5.5 | `xhigh` |
| Signing/crypto, auth/tenancy enforcement, concurrency, destructive migration, privileged destructive code, security gate/validator or unexplained routine-worker failure | `implementer-deep` | Opus 5.5 | `high` |
| Browser verification of a changed view | `ui-reviewer` | Sonnet 5.5 | `medium` |
| Boundary and failure-case analysis | `edge-case-analyzer` | Opus 5.5 | `high` |
| Critique pass (security-sensitive change, workflow critic) | `code-reviewer` | Opus 5.5 | `high` |

Plugin and built-in agents without a declared effort inherit the session's effort; pass
both `model` and `effort` on non-fork calls (low for scans, medium for routine work)
([TOOLING](../../../ai-governance/TOOLING.md#model-and-effort-for-plugin-and-built-in-agents)).

Role selection: default to `implementer` for implementation, CI fixes, docs, release
mechanics, smoke and post-deploy legs. Use `implementer-deep` only when the core is
signing/crypto, auth/tenancy enforcement, concurrency, a data-destructive migration,
code that deletes or overwrites as a privileged account, a security gate or validator (protected paths, path guards,
input validators), or a failure the routine model could not explain, and say why in
the brief. Never `general-purpose`.
Resume a worker only when its known context is under about 100k tokens; otherwise
start a fresh one with a findings brief. Where context usage is unavailable, do
not invent a count; reuse related work only while its scope remains focused.
Briefs are self-contained and short (exact files, sections, commands); provide
missing authority instead of requesting redundant whole-document reads. A report ends with a summary of
at most 40 lines and keeps detail in a scratch file.

How the choice is applied:

- **Bounded routine-work pilot:** for documentation, formatting and mechanical
  edits with a known solution and explicit acceptance check, call `implementer`
  with `model: "sonnet", effort: "medium"` on a non-fork call. This is a scoped
  call override; keep the declared defaults for ordinary multi-module work and
  the deep role/critique choices above. Do not use it for permission/CI controls,
  auth, concurrency, migrations or destructive/release operations. Honor an
  explicit owner model choice. If uncertainty or repair work grows,
  reassess the task and return to its normal/deep role as appropriate; retain
  the actual assignment and acceptance/repair evidence in the existing report.
- **Agent tool:** `subagent_type` selects the role's model and effort. A per-call
  `model` overrides the model; `effort` overrides the frontmatter on non-fork
  calls. Prefer the declared role defaults; do not silently inherit the manager's
  xhigh effort for routine plugin or built-in work.
- **Workflow:** set both on every stage: `agent(prompt, {agentType, model, effort})`.
  Scan stages use `agentType: 'scanner'`; the critique stage uses `'code-reviewer'`.
- **Built-in types** (`Explore`, `Plan`, `general-purpose`) run on Opus at the
  session's `xhigh` effort unless told otherwise. Prefer `scanner`; when a
  built-in type is required, pass `model: "sonnet", effort: "low"` for a scan
  or `effort: "medium"` for routine work. Use Opus/high for complex scope.
  Fork only when inheriting the whole parent conversation is actually necessary.
- **Escalate** to the deep role when investigation reveals one of its listed
  risks or the routine worker cannot explain the failure; include that reason.
  File count or a routine test failure alone is not a reason. Never downgrade a critique pass.
- Do not set `CLAUDE_CODE_EFFORT_LEVEL` or `CLAUDE_CODE_SUBAGENT_MODEL_FORCE`:
  either one overrides every per-task choice. `CLAUDE_CODE_SUBAGENT_MODEL` is not
  used either.
- **Context window:** every subagent auto-compacts at 160k tokens. The role
  frontmatter pins `autoCompactWindow: 160000`; Claude Code applies it only to the
  agent running as a subagent, and it only lowers the inherited window. The
  frontmatter field needs a recent Claude Code version (older versions ignore it).
  Plugin agents, built-in types and forks inherit the launching session's window,
  pinned by the tracked top-level `autoCompactWindow: 200000`. A new role carries
  the same pin; never raise it on a call or a Workflow stage.

- Name the role, model and effort in the assignment and in the report.
- Brief every delegate with "focused tests only". Ask for mutation tests, negative
  controls or stress runs only when the scope is security-critical
  ([RULES](../../../ai-governance/RULES.md#verification-and-completion)).

For a token-usage regression or cache-lifetime change, use the
[usage investigation notes](reference/token-usage.md); do not assume a longer
cache TTL saves tokens or that raw transcript totals equal subscription usage.
For Claude code navigation or language-server setup, use the
[code-intelligence procedure](reference/code-intelligence.md). Use LSP for a
specific definition/reference question when available; use bounded text search
for unsupported files or textual patterns. Diagnostics do not replace tests.
