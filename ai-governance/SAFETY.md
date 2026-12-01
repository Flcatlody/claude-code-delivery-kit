# Engineering safety

Read the sections for the surfaces the task touches. These are engineering
invariants: how to change each surface correctly. They are not approval gates for
routine work; the assistant applies them while carrying the goal to completion
([RULES.md](RULES.md)).

This file is a template. The sections below describe the kinds of surface that
usually need written invariants; replace the `<...>` placeholders with your own
paths and rules, and delete a section your project does not have. Keep each rule
checkable: name the file, the test or the command that enforces it.

## Authorized operations

Autonomy is opt-in. Without an entry below, the assistant's authority is the
baseline: read and investigate, edit and test in its own worktree, push its own
branch and open a pull request. Merging to `main`, deployment or publication, any
operation on production or a shared database or service, applying migrations
outside a test namespace, signing and release publication, forge administration,
external hosts and destructive data changes need an entry here (or a direct
instruction from the owner in the current conversation). Where the work needs one
that is not listed, stop at the PR and report the exact next step.

List each operation the owner authorizes, with its limits. This table is empty by
default; add a row only when you accept the assistant carrying out that operation
without a further request.

| Operation | Limits (hosts, branches, conditions) | Evidence required before and after |
|---|---|---|
| _none by default_ | | |

## Tests and databases
- Run tests only through one documented wrapper (`<your test command>`) that
  derives an end-anchored test database name from the checkout, refuses any
  non-test target and takes a lock per namespace. Never point a test run at
  production.
- Keep a DB-free exception small and explicit: a list of static readers that run
  without the application or a database (for example with `--noconftest`), and no
  others. It is not an escape route for application tests or a failing guard.
- Preserve the fail-closed guards in your root and package test configuration.
  Change a guard only when that is the goal, and prove that unsafe targets still
  fail closed. Never weaken or bypass a guard to make a failing test run.
- One suite at a time per namespace, including CI and subprocesses. Different
  worktrees use different namespaces; a shared template database is never a
  branch's mutable test database.
- Do not run suites concurrently with delegated shell-capable work in the same
  checkout. Keep checkout identity intact through imports, subprocesses and tools.
  (A subprocess tool such as a migration runner can be shadowed by an in-tree
  directory of the same name; run it as a subprocess and verify what it loaded.)

## Schema and migration
- Write migrations by hand; do not use autogeneration. Inspect the live migration
  chain, then prove upgrade, downgrade and upgrade again on this checkout's test
  namespace. Keep a schema-parity test's allowlist empty.
- Applying a migration outside a test namespace is an authorized operation (see
  above) and follows `<your migration procedure>`: take a recovery point, apply
  from the repository root, then verify health and schema. A down-migration needs
  the same procedure. Move a shared test template only in that procedure, never
  from an implementation branch.

## Authentication, tenancy and high-risk changes
Change security chokepoints and frozen checks only when that is the goal, never
incidentally. When one is the goal, state the intended behavior, cover its
invariant with tests and run one critique pass. A changed expected literal or
digest needs its reason beside the implementation change; it is not proof that the
new behavior is correct. Update such expectations deliberately with the behavior
they describe, preserving the underlying safety checks.

| Surface | Invariant (fill in) |
|---|---|
| Auth boundary: `<modules and config>` | `<who may call what, and the test that proves it>` |
| Tenant isolation: `<modules>` | `<how one tenant's data is kept from another, and the test>` |
| Secrets handling: `<modules and files>` | `<where secrets live, what may log them, and the scan>` |
| Audit trail: `<modules>` | `<which actions are recorded, how, and the test>` |

Never widen access as a side effect of another change: a change that grants more
than before needs that as its stated goal, its own tests and the critique pass.

List here the further surfaces (remote access, data models, background jobs,
integrations) that need deliberate scope and risk-based verification without
incidental refactoring.

## Builds and release exposure
- Build and publish a release only after its source changes are merged and the
  release component's CI is green on the integration tip. Publication is an
  authorized operation (see above).
- Discover the current version and published pins live; a version change in the
  tree does not prove a built or published artifact. Keep signing material, if you
  have any, outside agent and worker workspaces.
- Verify the artifact and run a real smoke test on each supported target before
  exposure. Publication that reaches installed users may not be recallable; publish
  only after those checks pass, then record the artifact identity, the smoke
  evidence and actual delivery.

## Frontend and service deployment
- A bare frontend build can overwrite the served output directory and desynchronize
  asset hashes with a content security policy. Scope local verification to the
  changed behavior as directed by [RULES.md](RULES.md); when a build is necessary,
  write to an isolated output directory. Use the documented deploy script for
  delivery and keep build, served assets and policy synchronized as one operation.
- Deployment and shared-service changes are authorized operations (see above). Run
  one at a time. Follow your deploy runbook,
  preserve a recovery ref and check service status plus health/readiness response
  bodies after restarting. Diagnose a failed health check before another operation
  on that service.

## Credentials, environments and recovery
- Give product environment values one documented home outside the repository, with
  permissions the services can read and nothing broader. Keep operator credentials
  the services do not read in a separate file with a separate group. CI dummy values
  belong in CI configuration; do not copy production values to CI.
- Inspect only the keys you need, without printing values. Keep remote URLs free of
  credentials and redact sensitive logs and artifacts.
- Before deleting unversioned data, take a backup and record its path and restore
  method. Bulk memory or configuration changes need a backup and a short manifest.
