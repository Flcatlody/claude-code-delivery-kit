# CI-only failures: isolation traps

When native CI fails on a test that passes locally, check these before touching
the product code; fix the test in a lead commit and say in it that the shipped
artifact is unchanged.

- CI containers often run tests as root, which bypasses file-permission checks.
  A test of a permission bit or an access denial passes or fails differently as
  root; run the code under test as an unprivileged user, or assert the
  behavior that does not depend on the bits.
- `monkeypatch.setattr(module.subprocess, "Popen", ...)` and patching
  `module.asyncio` attributes patch the whole process. A thread or watchdog task
  left by an earlier test then records as the launch or spins on the fake sleep
  (a suite can hang near the end with no failure). Record the threads alive at
  patch time and give them the real implementation; patch a module proxy with only
  `sleep` replaced. To find a hung test, send `SIGABRT` to the parallel worker that
  spins in state R inside the CI container and read the faulthandler dump (a
  sampling profiler may be denied ptrace there).
- Shell tests under `set -e -o pipefail`: `printf ... | cmd` where `cmd` exits
  before reading stdin dies of SIGPIPE with no result line; use a here-string.
  The same applies to `producer | grep -q`: `grep -q` exits at the first match and
  the producer can die of SIGPIPE under pipefail.
- Race tests with `asyncio.Barrier` gate both before and after the contended step.
- Parametrize ids must be deterministic across parallel workers (compressed bytes
  carry a timestamp, giving "Different tests were collected between workers");
  pass fixed `ids=[...]` and compare two `--collect-only -q` runs by checksum.
- Static security scanners run in CI with their own rules (for example bandit on
  broad directory permissions, hard-coded temp directories or raw SQL helpers).
  Fix the finding, or add a narrow suppression comment with a one-line reason
  where the code is deliberate.
- A test database namespace goes stale after a migration re-chain that keeps the
  same head id (the stamp still matches, columns are missing): use a fresh
  namespace.
- Local runs load the host's environment files, so settings carry values that CI
  lacks (feature flags, optional credentials). Pin the value in an autouse conftest fixture
  or pass it explicitly. Conversely, a test can fail only locally for the same
  reason.
- A bare `logging.getLogger("lib").setLevel(...)` in a fixture leaks to every later
  test on the same worker, so a log-record assertion elsewhere fails and moves
  between runs as the distribution shifts. Reproduce with a single worker and the
  polluter file before the victim file; fix with `caplog.set_level(level, logger=...)`.
- A frontend test failure may leave no detail in the CI job log (only "Command
  exited with code 1"; the junit report holds the assertion). Reproduce with the
  runner's dot reporter in the integration worktree and capture the summary line.
- An optional report-publishing step can fail on its own while the check it
  reports on succeeds; confirm which step actually failed the build.
