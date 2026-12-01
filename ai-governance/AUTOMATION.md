# Enforcement map

This is the single maintained map from [working rules](RULES.md) and
[engineering safety](SAFETY.md) to automated controls: native CI steps,
architecture tests, branch protection and the one SessionStart hook. There is no
coordination board and no managed execution broker; these controls are what binds.
A file's presence proves neither installation nor execution; report each probe's
actual result and scope. Search this map for the affected surface; it is not a
checklist to load or execute for every task.

Detecting a bad artifact does not prove that a weakened checker would be detected;
the [review method](../.claude/skills/adversarial-review/SKILL.md) describes bounded
checker probes, rule-specific controls and duplication that behavior cannot
distinguish. Use mutation or negative-control probes only for the security scope
[RULES](RULES.md#verification-and-completion) requires.

This file ships as a skeleton. Each row maps a rule to the control that enforces it,
the probe that shows the control works and the limits of that evidence. Fill the
`<...>` entries for your project; keep a row only when a real control exists.

## Control map

| Rule and source | Enforcement | Probe or evidence | Limits |
|---|---|---|---|
| RULES verification: merge and completion | Required native CI builds for the exact PR candidate, derived from the pipeline definition and compared with branch protection by `<your drift-check script>` | Live pipeline definition, protections, and candidate/build identity in the forge UI | Local checks are not native CI; stale, skipped or missing evidence is not a pass |
| RULES evidence: uncertain merge writes | `<your merge wrapper>` reports a failed or timed-out merge request as unknown and directs a PR/target readback before any retry; exit codes and merge guards are preserved | A test against a local bare repository that drops the reply after the write | A forge outage can still hide the outcome until readback |
| RULES subagents: model, effort and context roster | Every `.claude/agents/*.md` role pins model, effort and a 160k window; [sdd-dispatch](../.claude/skills/sdd-dispatch/SKILL.md) lists matching pairs. Tracked settings pin the inherited window at 200k, 20k shell and 12k file-read output caps, Ultracode off and four concurrent subagents at depth one | `.claude/settings.json` and the role frontmatter; a structural test can freeze both | Settings readback does not prove an existing session reloaded them |
| SKILL-POLICY: skill shape | Every `.claude/skills/<name>/SKILL.md` has `name` equal to its kebab-case directory and a 20-1024 character quoted `description`; local links resolve | `<your governance-docs test>` | Shape only; it does not judge usefulness |
| MEMORY-POLICY: store hygiene | `scripts/py/check_memory_store.py` checks index format and links, orphans, frontmatter, duplicate names, secret-like content and size limits; exit 0, 1, 2 or 3 | `scripts/tests/test_check_memory_store.py`; run at goal close | A clean store says nothing about whether a memory is still true |
| SessionStart context | `.claude/settings.json` registers exactly one `SessionStart` command hook (no matcher, so startup, resume, clear and compact) that runs `scripts/sh/claude-session-start.sh` and loads the `session-start` skill without a command | `scripts/tests/test-claude-session-start.sh` covers the script's output, bounds, timeouts and failure fallbacks | Registration does not prove a particular session executed it |
| SAFETY tests: suites and databases | Test wrapper namespace, exclusion mechanism and the fail-closed test-database guards | `<your wrapper> --print-ns`, guard behavior tests and native CI logs | A namespace identity alone is not a mutex |
| SAFETY schema: migrations and models | Hand-written migration procedure; a schema-parity test with an empty allowlist | Upgrade/downgrade/upgrade evidence on the checkout namespace and the deploy record | Schema parity does not prove services were stopped or a data-preserving rollback |
| SAFETY auth, tenancy and roles: protected surfaces | `<your structural and behavior tests for the protected surfaces>` plus an independent critique pass | `<your architecture tests>` and the candidate-linked review | Frozen digests detect change, not correctness |
| SAFETY secrets | A secret scan in CI and before push (`<your scanner>`) | The scan's exit code on the exact candidate | A scanner finds known shapes only |

## Change discipline

`CLAUDE.md` routes to the core. Skills under `.claude/skills/` and roles under
`.claude/agents/` supply task procedures, not additional authority, mandatory
reviews or global context. Load only what the task needs. The tracked
`.claude/settings.json` holds the environment caps, the single SessionStart hook and
the compaction window. It carries no permission mode: a no-prompt mode is a
user-level choice, because Claude Code ignores that value in a repository file.

When changing a control, update this map in the same change, preserve the product
behavior tests and add meaningful failure coverage for the new boundary. Run a
critique pass on security, gate and other high-risk behavior. Distinguish structural
tests, executed behavior, native CI and skipped checks. Historical map wording and
old gate counts are not acceptance criteria.
