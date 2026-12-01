---
name: test-runner
description: "Choose tests for the changed behavior while preserving checkout identity, namespace exclusion and fail-closed database guards; run the static gates CI runs before pushing."
---

# test-runner

Read [test safety](../../../ai-governance/SAFETY.md#tests-and-databases). This
skill is a pattern: replace each `<your ...>` command with your project's own.

Application and database tests go through one wrapper script
(`<your test wrapper>`) that owns three things: the test database namespace
derived from the checkout, an exclusion lock so only one suite runs per
namespace at a time (CI included), and a fail-closed guard that refuses a
database that is not a test database. Inspect the namespace with the wrapper's
print option before a run. Do not run suites while delegated shell-capable work
shares the checkout. The wrapper's lock provides exclusion; a process-name scan
alone is not an atomic lock. Never weaken a conftest database guard.

Use parallel workers (`-n auto tests/test_relevant.py`) for a targeted repair,
a diff-derived surface selection for the usual change, and the wrapper's bounded
worker default for required full coverage. A single worker (`-n0`) is for the
database-free governance runs below and for an ordering repro; any explicit
worker option overrides the default. Read the wrapper's `--help` (usage only; it
must not touch the database or take the lock) and inspect how CI selects tests; an unresolved
selection falls back to full coverage. A targeted success proves only those
tests. A collection-only invocation can still inherit parallel-runner defaults,
so use the wrapper and an explicit worker option.

If you spread test runs over several machines, route each run wholly to one
machine through a single splitter script (`<your split-tests script>`) with a
plan mode that prints the machine and why without running. Its last output line
should name the machine and the suite's exit status, and the script should exit
with the suite's exit code. A run that could not start on its assigned machine
must exit with a distinct code: report it, never rerun it elsewhere, and never
read a missing run as a pass. A test that needs the real Git history or refs runs
on the machine that holds the checkout.

Use a helper script for the interpreter when a worktree lacks its own virtual
environment. Check collected and executed counts so an empty match cannot
masquerade as coverage. Preserve applicable cancellation, uncertain-outcome and
security/failure-path checks. Once a check passes, repeat it only for a changed
candidate, a failure or an unresolved or new risk; otherwise retain its evidence
and continue. The lead still owns required native CI on the exact combined PR
candidate; local evidence does not substitute for it.

Before pushing Python changes, run the static gates of the affected CI job with
that interpreter's `bin/` first on `PATH` (a format checker may call `ruff`):
format check, lint and type check, as the pipeline defines them for that
package. Their failure fails the job before its tests run, so passing pytest
alone does not predict CI.

Never retarget production credentials with a broad string replacement: the
wrapper changes only the end-anchored database path and owns namespace
derivation; branches never migrate the shared template database. If the
migration tool shares a name with an in-tree directory, run it as a subprocess
from the repository root so the in-tree package does not shadow the library.
Diagnose ordinary test failures and fix within scope; report actual results,
skips and gaps without claiming local checks replaced native required CI.

## Database-free governance checks

Only static files that your selection script explicitly lists as governance
checks may use CI's no-conftest route. Run the selected files with the resolved
interpreter as `-m pytest --noconftest -n0 -p no:cacheprovider`. Do not add
application or database fixtures, and do not use this route to bypass a failing
guard.

## Surface-specific checks

For slow local feedback, time the actual repeated lint, typecheck, test, start
or codegen command (for example `/usr/bin/time -p <command>`, preserving its
exit status). Compare the same scope, environment, cache state and competing
workload. Optimize the largest repeated wait; validate a faster alternative
against the existing check before relying on it. Keep timings and executed scope
in the existing issue or PR evidence, separate from native CI wait and human
intervention time. Do not add full-suite runs solely to collect timing data.

Load only the recipe for the changed surface:

- Frontend layout, contrast and clipping: [isolated browser fixtures](reference/frontend-layout.md).
- A new route, schema field, audit action, permission key, test file or pin that
  a structural test keys on: [architecture gates by change type](reference/arch-gates.md).
- A test that fails only in native CI: [isolation traps](reference/ci-isolation.md).
