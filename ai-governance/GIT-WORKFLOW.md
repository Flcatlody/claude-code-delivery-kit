# Work and delivery

Read with [RULES.md](RULES.md). By default the goal authorizes implementation,
verification, a push of the owned branch and a PR. Merge, deployment, publication
and any other operation beyond that are delivery steps the owner must list in
[SAFETY](SAFETY.md#authorized-operations) (empty by default). For each listed step
the lead carries the issue through without asking for separate approval; for an
unlisted step the lead stops at the verified PR and reports what remains.

## Branches

- `main` is the integration branch: every change lands there through a PR whose
  required native builds passed.
- If you deploy from a checkout, a `production` branch (or tag) records the
  deployed state: a deployment advances it to the target commit and pushes it,
  so the deployed state is always a recorded ref. Document the exact procedure
  in your own deploy runbook.

## Start

Read-only investigation needs no setup. For writing:

    git fetch origin main
    git worktree list
    git worktree add ../worktrees/issue-<number> -b issue/<number>-<scope> origin/main

Link the work to a forge issue. Create one with the [issue template](templates/ISSUE.md)
when none exists. Create an optional [design record](templates/CONTRACT.md) only
when an architecture decision needs more explanation than the issue holds.

## Implementation and commits

Use a branch named for the issue; do not commit directly to `main`, because branch
protection requires builds. Use Conventional Commits, link the issue, and attribute
only the actual author model in a `Co-Authored-By:` trailer. A `commit-msg` Git
hook may check that shape. Run your secret scan (for example `gitleaks` or a
project script) before pushing, and keep secrets out of commits, URLs, arguments
and PR bodies.

## PR and CI

The [PR template](templates/PR.md) records the behavior change, the checks actually
run and any remaining risk. Link the forge's UI pages for issues, PRs and builds;
do not present API IDs as UI numbers.

Required native builds come from the live pipeline definition and the forge's
branch protection. Compare them (a small script that diffs the two is worth
writing), then inspect the current PR candidate and its native builds. A
remembered job list is not evidence. Read the relevant raw pipeline/protection
sections when changing them or diagnosing drift; do not load the entire pipeline
definition for routine delivery. Keep triggered and required jobs aligned after
changes. A local mirror of CI is a convenience, never a substitute for native CI.
Do not push another change to an integration branch while its main test build
runs; assemble the next candidate separately.

## Merge

When merging is an authorized operation, merge once every required build passes
for the exact PR candidate and the critique pass for a security-sensitive change is
resolved; otherwise leave the PR ready and report the candidate identity. Reread the head and
candidate identity before merging; a stale success or an unrelated build does not
count. If the platform blocks a merge, diagnose and fix the cause; do not override
it. If a merge request returns an error or times out, read the PR and target back
before retrying: the merge may have happened.

## Team work: one lead integrator

With one or more subagents, the parent session is the lead integrator and owns
every merge and deployment (each only where SAFETY authorizes it; merging worker
PRs into the lead's own integration branch is part of the baseline). Changes reach `main` in integration batches, so the
required native builds run once per batch instead of once per PR. Configure the
pipeline so that its pull-request triggers match only `main`: a PR that targets an
integration branch then starts no CI, and the batch PR's candidate builds are the
evidence.

1. **Plan.** The lead splits the goal into disjoint scopes (files, issues) with
   dependencies, opens the batch branch `integration/<yyyymmdd>-<n>` from
   `origin/main`, and starts each subagent in its own worktree on its own branch
   from `origin/main`. For each subagent it chooses the role, model and effort that
   fit the task from the
   [model and effort table](../.claude/skills/sdd-dispatch/SKILL.md#model-and-effort).
2. **Implement.** Each subagent implements its scope, runs the focused checks,
   commits, pushes its branch and opens a PR against the integration branch. It
   does not wait for CI and never triggers, re-runs or cancels builds itself. It
   reports the PR number, head commit and check results to the lead (`SendMessage`
   or its final result). A subagent never merges or deploys.
3. **Assemble.** The lead reviews each sub-PR, runs the critique pass that
   [RULES.md](RULES.md#verification-and-completion) requires for security, gate,
   validator and signing changes, and merges the sub-PR into the integration
   branch. The owning subagent resolves implementation conflicts on its own
   branch; the lead assesses the result and retries integration. Before the batch
   PR, run the whole set of structural/architecture gates on the merged
   integration tip ([arch gates](../.claude/skills/test-runner/reference/arch-gates.md))
   and make sure there is exactly one migration head, if your project has migrations.
4. **Batch PR.** The lead opens one PR from the integration branch to `main`. Its
   required native builds run once, on that exact candidate. When every required
   build passes, the lead rereads the candidate and, if merging is authorized,
   merges it; otherwise it reports the candidate and stops. While a batch PR is
   building, new sub-PRs target the next integration branch. Publish related fix,
   test and artifact-pin changes as one ready candidate instead of successive
   partial pushes that cancel each other's builds.
5. **Red batch.** Never merge a red batch. Map each failing test to the change that
   caused it. The owning subagent fixes it on its branch and the lead merges the
   fix into the integration branch (one new batch run), or the lead reverts that
   change's merge commit on the integration branch and ships the rest. An
   infrastructure failure is re-run through the forge's job re-run, not with a new
   commit.
6. **Deploy once (if authorized).** After the batch merges, the lead runs one deployment that
   advances the deployed ref to the merged commit, then verifies health, closes the
   issues and removes the integration branch and the subagents' worktrees and
   branches.

The same ownership applies to a single-worker goal: only the lead opens the batch
PR to `main`. A worker PR opened against `main` by mistake is replaced by one
against the integration branch: discard the old PR and cancel its running builds.

Subagents coordinate through the lead and native agent messaging; there is no
separate board or lock. If two lead sessions run at once, each still follows the
one-deployment-at-a-time rule below.

## Deployment

When deployment is an authorized operation and the goal needs it, the lead
integrator deploys, following your deploy runbook and the applicable
[safety sections](SAFETY.md). Run one deployment at a time per host: before starting, check service state and whether another deploy, migration
or restart is already running. Keep a recovery ref, verify health, readiness and
the served artifact identity, and record the evidence. Run migrations with
services stopped when your safety notes require it; sign and smoke-test release
artifacts on a real target before publication.

Roll back with a history-preserving revert and the matching deployment procedure;
migrations also need their tested downgrade.

## Completion and cleanup

Before closing, apply [SKILL-POLICY](SKILL-POLICY.md) for a repeated or non-trivial
reusable procedure; do not duplicate an existing script or skill. No new skill or
memory entry is required when nothing reusable changed. Non-derivable lessons go to
memory and `scripts/py/check_memory_store.py` exits 0
([MEMORY-POLICY](MEMORY-POLICY.md#goal-close)).

Close the issue once the goal and its delivery are evidenced; a merged PR alone does
not prove deployment. Match the original acceptance criteria to implemented behavior
and evidence before closing; a prior Closed state is not that evidence. An
assistant-proposed exclusion is not an owner decision: link the actual owner
instruction in the issue when it changes acceptance scope. Record the behavior
changed, the checks actually run, the delivery identity and any remaining limitation
in the forge.

Then confirm that the worktree is clean, the PR is merged and the delivered target
carries every source-branch change. Remove the worktree and delete the local and
remote source branches. Keep them while a PR is open, the worktree is dirty, or work
is missing from the delivered target.
