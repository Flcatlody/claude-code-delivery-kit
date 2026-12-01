# Memory

Memory supplies reusable operational lessons and access pointers; it is not a
rule store, authorization source, task tracker or current-state report. Read a
memory only when a relevant lesson could help. No global kickoff card or
compulsory memory read is required.

## Store

The shared store is the Claude Code memory directory of the project:
`~/.claude/projects/<project-slug>/memory/`, where the slug is the project path
with every non-alphanumeric character replaced by `-`.
`scripts/py/check_memory_store.py` derives it from the current directory and takes
`--store` to override. Claude Code loads the index into every session, so the
index must stay short.

| Path | Purpose |
|---|---|
| `MEMORY.md` | Active index: one line per memory, `- [Title](<name>.md) — hook` |
| `<name>.md` | One active memory: frontmatter (`name`, `description`, `metadata.type`) and a short body |
| `ARCHIVE.md` | Cold index in the same line format, pointing into `archive/` |
| `archive/<name>.md` | Archived memories: not loaded automatically, kept for history |

Memory types are `user`, `feedback`, `project` and `reference`. Quote
`description` as a complete string so a `#` cannot truncate it. Credential values
never enter memory, artifacts or chat; a protected file owns them, and memory or
your infrastructure notes only point to it.

Follow [RULES.md](RULES.md) for current procedure. Historical directives stay
historical even when a memory calls them permanent. Check current Git, forge and
system evidence before relying on a stored observation.

## What to record

Record a lesson only when it prevents meaningful repeated investigation and is not
already captured by code, a test, a runbook or a skill. A repeatable procedure
becomes a skill instead ([SKILL-POLICY](SKILL-POLICY.md)). Keep one topic per file,
in English. Current versions, deployed state, test counts, PR status and task
progress belong in live systems, not in memory. Update an existing memory rather
than adding a near-duplicate, and delete one that turns out wrong.

## Goal close

At the close of each goal the manager session:

1. records only the non-derivable lessons the goal produced, and
2. runs `scripts/py/check_memory_store.py` and acts on its exit code:

| Exit | Meaning | Action |
|---|---|---|
| 0 | Clean | Nothing |
| 1 | Integrity error: broken or malformed index line, orphan file, bad frontmatter, duplicate name, secret-like content | Fix it now |
| 2 | Usage error: bad flag, or a store path that does not exist or is not a directory (a project with no memory store yet exits 2, not 1) | Fix the invocation, or pass `--store PATH`; nothing to repair when no memory has been saved yet |
| 3 | Consolidation needed: index, a file or the active store is over its limit | Run the `archive-memory` skill |

The checker finds the default store from the main checkout of the enclosing Git
repository, so it gives the same answer from the repository root, a subdirectory
or a linked worktree. Outside Git it uses the working directory.

Default limits: index at most 150 lines and 12 KiB; each active memory at most 6 KiB;
active store (index plus active files) at most 64 KiB. The script takes flags to
change them.

Optionally run the same check on a schedule (for example a weekly cron job that
appends `exit=$?` and a timestamp to a log) and set `MEMORY_CHECK_LOG` to that log
for the SessionStart hook, which then includes its historical result. It is not a
required startup read. A nonzero historical result calls for a current checker run
before repair or consolidation; a repaired store must not be archived again merely
because that log is stale.

## Consolidation

When the check reports consolidation, or the store holds duplicates or stale
lessons, run the `archive-memory` skill:

1. Take a dated backup of the whole store outside it.
2. Merge duplicates into one memory and update their index lines.
3. Move stale lessons (superseded, about removed systems, or now captured in code,
   tests, runbooks or skills) to `archive/`, and move their index lines from
   `MEMORY.md` to `ARCHIVE.md`.
4. Delete lessons that are wrong. Preserve credential and access pointers.
5. Rerun the check until it exits 0, and report what moved and how to restore it.

Do not change another session's in-progress task pointers as part of unrelated
work. For a handoff, link the issue and branch and only the non-derivable
constraints its successor needs.
