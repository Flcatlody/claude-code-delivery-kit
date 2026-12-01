# Working rules

Shared authority for work on your project. Direct instructions from the project
owner take precedence. Claude Code model/settings instructions describe that
runtime; other tools must report their actual capabilities, never invented
telemetry.

Adapt this file to your project: replace each `<your ...>` placeholder, delete
rules you do not want, and keep the rest short enough to be read in every session.

## Authority and autonomy
- Autonomy is opt-in. The owner's goal authorizes the baseline: investigate,
  implement and verify in an owned worktree, push the owned branch and open a PR
  against the integration branch. Anything beyond that (merge to `main`,
  deployment or publication, production or shared-database or shared-service
  operations, migrations outside a test namespace, signing and release
  publication, forge administration, external hosts, destructive data changes)
  needs an operation the owner lists in [SAFETY](SAFETY.md#authorized-operations),
  empty by default, or a direct instruction in the current conversation. Within a
  listed operation, carry the goal through without intermediate approval; where
  the work needs an unlisted one, stop at the PR and report the exact next step.
- Honor explicit scope limits such as "implementation only", "no push" or
  "no deploy". Ask only for a material ambiguity without a sensible default;
  resolve routine engineering choices and failures from code, data and current
  context.
- A runtime that must not merge or deploy (for example a second assistant used
  only for implementation) implements in owned worktrees, verifies, pushes and
  opens PRs for the lead; it targets the lead's integration branch when one is
  known, otherwise `main`, and never merges or deploys unless the owner changes
  that limit.
- No global kickoff, memory sweep, mandatory contract, execution brief or second
  task tracker. Your forge owns goals, priorities, progress and delivery
  evidence. Historical plans, contracts, reviews and memories are background,
  not policy.

## Implementation discipline
- Establish the observable outcome and a suitable check before editing. For a
  bug, reproduce the failure where practical; verify the changed behavior and
  its relevant failure path. Keep a multi-step plan brief and in the existing
  issue or conversation, without another required artifact.
- Implement an early working slice through the real screen/API/state path and
  check success/failure behavior (and the rendered UI where relevant). Helper
  files alone are not a working outcome. Expand from the verified slice.
- Explain assumptions or tradeoffs that materially affect the result. Prefer
  the simplest supported interpretation; ask only when the ambiguity rule above
  applies. Flag an unnecessarily complex approach before implementing it.
- Use existing patterns and the smallest complete solution. Add abstractions,
  options or dependencies only for an actual requirement; retain documented
  safety boundaries and realistic failure handling.
- Tie edits to the goal or a necessary dependency. Preserve surrounding style,
  remove code made unused by this change and report unrelated findings without
  incidental cleanup. Refactor when it helps the requested behavior, not merely
  to satisfy a size preference.

## Evidence
- Git and live code establish implementation; the forge establishes
  issue/PR/build state; the running system establishes deployment. Documents
  explain procedure and memory supplies leads, neither proves current state.
- Verify state after writes. Reconcile an uncertain or timed-out operation
  before retrying; neither a successful request nor a timeout proves its outcome.
- Preserve cancellation, uncertain-outcome, partial-failure and security
  checks. Reuse valid evidence; rerun affected checks for changes, failures or
  unresolved risks. Never skip necessary evidence for a time or token cutoff.
  End a broad review when acceptance and the required checks are satisfied.

## Workspace
- Inspect branch, status and ownership before writes. Use an owned worktree and
  branch from `origin/main`; preserve peers' work. The deploy checkout (if you
  have one) tracks the deployed ref and changes only during deployment. `main`
  is the integration branch. Follow [GIT-WORKFLOW](GIT-WORKFLOW.md).
- A team has one lead integrator. Delegates use their own worktrees, open PRs
  against the lead's integration branch, and stop there. Only the lead merges
  the batch to `main`, waits for native CI and deploys, each only where
  [SAFETY](SAFETY.md#authorized-operations) authorizes it. Use native agent
  messages; no coordination board, separate mailbox or additional tracker.
- Keep secrets out of arguments, output, memory, artifacts, commits and PRs.
  Use protected credential files and access pointers; document where product
  environment values live in your own infrastructure notes.

## Context and tool use
- Apply instructions already loaded from the current checkout; do not reread or
  reinvoke an unchanged source. Reload after a source/checkout change or missing
  context. Load safety, infrastructure, skill references and runbook sections
  only when the affected surface needs them.
- Reuse verified findings for unchanged sources. Reread to resolve a specific
  missing fact or verify a changed source, and limit the read to the needed
  section. Continuation summaries retain verified decisions and source pointers,
  remaining concrete unknowns, and the next edit or check; resume from those
  findings rather than rebuilding a broad reading list. Compaction alone does
  not restart discovery. When reading stalls progress, name the missing decision
  and the next edit.
- Keep tool output small at the source: bounded `rg`, relevant file ranges,
  `git diff --stat` before hunks and selected API/log fields. Batch independent
  bounded reads and process large logs locally, retaining source pointers and
  failure details. Keep dependent edits and checks sequential. Capture test
  exit status even when shortening output through a pipe
  (`set -o pipefail`). Narrow truncated queries rather than overlooking evidence.
- Use available LSP for definitions, references and diagnostics where the
  language is supported; verify its project environment, and keep bounded text
  search plus behavioral tests for unsupported files
  ([code intelligence](../.claude/skills/sdd-dispatch/reference/code-intelligence.md)).
- Plugin skills supply applicable capabilities, not extra mandatory pipelines.
  Project rules override plugin approval loops, task ledgers, unconditional
  planning and repeated reviews. Do not reread every file a delegate inspected:
  inspect its evidence and the code needed to assess or integrate the result.
- Shared-component owners supply a commit-linked props/events (or API) contract
  and a working example in existing documentation. Consumers inspect internals
  only for missing evidence; hand changed interfaces to the affected owners.

## Subagents, workflows and token use
- In Claude Code, reserve the lead's context for coordinating agents and
  assessing their reports. Delegate task investigation, implementation and
  focused local verification regardless of task size; give a small task to one
  worker as a cohesive scope. The lead reads relevant evidence/diffs to assess
  results, owns briefs, integration, native CI and delivery verification, and
  does not conduct a parallel task investigation or implementation that could
  bias that assessment. Direct conversation and status answers from available
  evidence need no worker.
- Keep at most four workers active (this is a ceiling, not a target), including
  resumes, forks and Workflow stages, and respect any lower platform cap. Only
  the lead delegates; workers do not spawn children. Do not stop a worker unasked;
  its liveness is its newest transcript timestamp.
- Split long work at verified behavior boundaries. Related fixes stay with the
  owner through its message channel (calling the same role again starts fresh).
  Explore/Plan agents are single-use. Resolve shared interfaces before dependent
  work.
- Use concise briefs with ownership, relevant sources and required evidence;
  apply [sdd-dispatch](../.claude/skills/sdd-dispatch/SKILL.md) for the
  procedure.
- A Workflow requires an explicit request from the owner for the current goal;
  automatic Ultracode is off. Use scan stages plus one critique, never a separate
  verifier/adversarial/refute worker per finding. A large issue list is not an
  instruction to fan out. Reuse workers for related corrections, fresh scopes
  for unrelated work; bound CI waits with one background poller or Monitor.
- Claude role/model/effort selection lives in the
  [dispatch table](../.claude/skills/sdd-dispatch/SKILL.md#model-and-effort);
  [TOOLING](TOOLING.md#runtime-token-controls) owns its context/output controls.
  Do not override those controls to evade task choices or limits. Other runtimes
  use their available capabilities and limits. Report model, effort and context
  usage only when actually exposed. No numeric task token budget is set.
- On comparable tasks, retain acceptance, repair cycles, first working behavior
  and elapsed time in existing reports; separate human/CI waits. Do not claim
  unmeasured savings.

## Verification and completion
- Run checks that exercise the change and its failure consequence. Targeted
  local test runs use every available core unless a selection must stay serial
  (a DB-free static reader, an ordering repro, a suite that fails inside
  parallel workers). Do not run the full local suite or the local CI mirror
  because old guidance says so. Broaden only when the goal needs it; after
  failures fix and rerun the relevant check. Follow the affected
  [SAFETY](SAFETY.md) sections.
- If you have more than one test machine, route each run wholly to one machine
  through a wrapper, and report a run that cannot start instead of silently
  running the selection elsewhere. The wrapper's results are local evidence only.
- Required native CI builds must pass on the exact PR candidate before merge.
  Local checks are not CI evidence. Never present missing, stale, skipped or
  failed checks as passing; report their actual scope. The lead verifies the
  required builds on the exact combined candidate; keep one bounded background
  CI waiter.
- Security, authorization, gate, validator and signing changes get one critique
  pass before merge; fix its findings. Mutation tests, negative controls and
  repeated stress runs are reserved for security threats: auth/tenancy, secrets,
  signing/release publication, remote access, security gates and validators.
- Complete the delivery steps the goal and the authorized operations cover, and
  verify live state before closing the issue; if a step is not authorized, report
  it as pending, not done. Record changed behavior, real checks, delivery identity and limitations in the
  forge, then clean delivered worktrees and branches per GIT-WORKFLOW.
- At closure, update a skill for a repeated or non-trivial reusable procedure,
  without duplicating an existing script; apply [SKILL-POLICY](SKILL-POLICY.md)
  in the same PR. Memory holds reusable, non-derivable lessons only; run
  `scripts/py/check_memory_store.py` ([MEMORY-POLICY](MEMORY-POLICY.md#goal-close)).
- Repository artifacts are written in one language (English here); chat uses the
  owner's language.

## Failure handling
- Diagnose ordinary failures, fix within scope or try another approach, and
  continue. Do not turn routine engineering decisions into approval questions.
- Before a destructive data or configuration change that is authorized, keep a
  recovery point; this is engineering hygiene, not an approval gate.
- If the platform denies an action, or an operation is not authorized, do not
  bypass it. Complete the remaining authorized work and report the specific
  blocker and required next step.
