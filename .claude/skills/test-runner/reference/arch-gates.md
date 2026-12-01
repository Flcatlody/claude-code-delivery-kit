# Architecture gates by change type

Many projects keep structural tests that inspect the repository itself instead of
running a feature: they freeze a route inventory, check that every request-body
string field has a bound, or pin the digests of security-relevant files. Issue
tests alone miss these gates, and a focused run by changed file misses the
inventory and pin tests that key on what the change adds; native CI then fails
late. Keep a table like the one below for your project, name the matching gate in
every worker brief, and run the whole gate set on the merged integration tip
before opening the batch PR to `main`. Never add a pin, seed or baseline row just
to satisfy a gate.

Example shape of the table (the gate names are illustrative; define your own):

| Change | Gate (targeted run) |
|---|---|
| a field on a request body schema | the "string fields are bounded" gate |
| a new route | the route inventory gate |
| a new test file | the "tests reference real routes" gate |

Rules that are not obvious from gate names:

- A gate that follows names, not values, is defeated by indirection (a value built
  in a fixture, a constant defined elsewhere). Know which shapes your gate sees
  before relying on it.
- A digest-freeze gate pins file digests. Record a deliberate edit with the gate's
  own "deliberate move" comment (old digest to new digest, plus the test that
  covers the change), never a new pin. Put new behavior in files outside the
  frozen set.
- Feature-level pins can live outside the structural test files: a route matrix
  built by walking the router, or a declaration count (`len(...) == N`) in a
  policy test, fails on the merged tip exactly like a gate. Before the batch PR,
  search the tests for those shapes and run the files the search names. Re-freeze
  a decided change with a dated comment that names the decision; never route
  around it.
- Cross-branch breaks show up only on the merged tip: run the gate set and the
  per-module tests of every module whose router gained routes there.
- A duplicated decision site is a gate defect waiting to happen. Where a gate says
  "one authoritative derivation", remove the second literal instead of adding a
  second assertion.
