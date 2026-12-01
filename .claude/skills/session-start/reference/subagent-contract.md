# Scoped assignment notes

Optional prompt guidance for useful independent work under
[shared rules](../../../../ai-governance/RULES.md); no verbatim block is required.

Name the goal, acceptance, exact writable paths, checkout/branch owner, relevant
source pointers, permitted tests, a private scratch directory, budget and delivery boundary.
Select focused tests for the changed behavior and its failure consequence.
Do not skip necessary evidence for an arbitrary time budget; broader local
checks require a scope-based reason, while native CI supplies regression coverage.
Read-only agents do not write to the repository or live systems.
The parent owns integration and delivery; never move its HEAD or overwrite peer
files. In team work the subagent's delivery boundary is an open PR: push its own
branch, open the PR against the lead's integration branch, report the PR number
and head commit, and leave CI, merge and deployment to the lead. A scope may assign
bounded scratch probes without production access.

Use only needed context and read current evidence. Diagnose and repair ordinary
errors within scope, then report actual changes/checks and remaining gaps.
Model and effort follow the [sdd-dispatch table](../../sdd-dispatch/SKILL.md#model-and-effort);
name them in the assignment. No mandatory ledger or universal suite is implied.
Shared test namespaces and live resources still need exclusive ownership; no secret
belongs in a prompt, tool argument or report. Record actual model/effort when known.
