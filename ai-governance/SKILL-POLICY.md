# Skills

Skills under `.claude/skills/<name>/SKILL.md` hold repeatable task procedures:
commands, ordering, pitfalls and checks. They carry no authority and add no
approval gates; policy stays in [RULES.md](RULES.md) and the documents it routes
to. Claude Code lists every skill's name and description in each session and
loads the body only when the skill is used, so a good description is what makes
a skill get picked.

## When to create or update a skill

The manager session turns a procedure into a skill, or updates the existing
skill, when either of these happens during a goal:

- it runs the same multi-step procedure a **second time** (in this goal or a
  later one), or
- it discovers a **non-trivial procedure**: several ordered steps, non-obvious
  commands or flags, or a pitfall that cost real investigation.

Prefer updating an existing skill over adding a near-duplicate. A procedure that
is a single obvious command, or that a script already encodes, needs no skill;
improve the script instead. Only reusable, non-derivable facts belong in memory
([MEMORY-POLICY](MEMORY-POLICY.md)); other one-off facts need no new entry.

## How

1. Use the `skill-creator` skill to draft or revise it: description, body and,
   where useful, a quick check that the description triggers for the intended
   requests.
2. Put the skill change in the **same PR** as the work that exposed the
   procedure, so its review and CI cover both.
3. Record the created or updated skill in the PR description and the issue note.

## Shape

- Directory and `name` are the same kebab-case slug (`^[a-z0-9]+(-[a-z0-9]+)*$`).
- `description` is one line, 20-1024 characters, starting with what the skill
  does and then when to use it. Quote it, or at least never let an unquoted value
  contain ` #`, which YAML would treat as a comment.
- The body is English, procedural and short. Link to governance and runbooks
  instead of copying their rules. Long material goes in a `reference/` file
  next to `SKILL.md`.
- No approval, escalation or authority language. A skill may state real
  technical warnings (for example "this command publishes on `--help`").
- Every local link resolves.

A structural test that checks the name, slug and description of every skill and
resolves the links in each `SKILL.md` keeps these rules from drifting (see the
[arch gates](../.claude/skills/test-runner/reference/arch-gates.md) pattern).
