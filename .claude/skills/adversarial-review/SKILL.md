---
name: adversarial-review
description: "Run an optional critique pass on consequential behavior or a concrete design decision using reproducible evidence."
---

# adversarial-review

Read [shared rules](../../../ai-governance/RULES.md), the affected
[safety sections](../../../ai-governance/SAFETY.md) and the actual candidate.
Security, authorization, gates, validators and signing changes get one critique
pass before merge; other changes need none unless it adds useful evidence.

Choose the useful lens for the affected boundary. Inspect the real callable,
control flow and failure behavior; use bounded isolated probes when they add
evidence. Workflow shape: scan stages plus one critique stage; no separate
verification, refute or judge stage, mandatory tier, fixed roster, mutation
battery or voting. The controller acts on the critique directly and fixes real
defects. Routine implementation repairs continue within scope.

For a gate, catching a bad artifact does not show that tests would catch a broken
checker. Mutation probes are only for security-critical changes
([RULES](../../../ai-governance/RULES.md#verification-and-completion)); there, when they add useful evidence, weaken the checker's own
collection and decision arms as well as its target. Identify the test that fails
for each selected defect; a syntax or import failure does not establish detection.
Each control should assert its intended diagnostic or outcome, not merely a
nonempty problem list: an unrelated finding can hide the missing rule. Retain
discriminating regression coverage when it is needed beyond the scratch probe.

Distinguish missing coverage from an equivalent mutant. If the intended invariant
is one authoritative derivation, a second literal with identical values may be
indistinguishable by behavior. Remove that duplicate source or bind the derivation
structurally; do not claim a weaker assertion detects it. Record the survivor's
meaning and any remaining uncertainty. See the [resource guidance](reference/budget-playbook.md).

Use [the critique template](../../../ai-governance/templates/REVIEW.md) to record
candidate identity, actual method, consequence, reproduction, resolution and
remaining gaps. Static reads and unexecuted probes are not behavioral proof.
