# Critique resource guidance

Follow [shared rules](../../../../ai-governance/RULES.md); no numeric token budget.
Critique effort follows consequence, affected behavior and remaining uncertainty.
Shape: scan stages plus one critique stage, no separate verification or refute
stage. Keep token use lean: few agents, read-only Explore agents for scanning,
lower effort for mechanical stages; do not repeat a delegated search. Reuse
context, bound probes and stop repeated broad work once the relevant checks pass.
The controller acts on the critique directly; report what evidence remains missing.

Probe checkers with mutations only for security-critical changes (RULES); otherwise
read the code and run the focused tests. For those changes, watch for an unobserved
checker defect: a weakened collection or decision arm can
survive tests that only mutate the checked artifact. Spend probe effort on a
specific rule and its expected diagnostic. An equivalent survivor needs a reasoned
classification, not repeated weak assertions; duplicated authority may need a
structural remedy. See the [review method](../SKILL.md) for these distinctions.
