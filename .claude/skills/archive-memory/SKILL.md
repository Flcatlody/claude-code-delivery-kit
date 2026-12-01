---
name: archive-memory
description: "Consolidate the shared memory store when check_memory_store.py reports exit 3 or the store holds duplicate or stale lessons: back up, merge, archive, re-check."
---

# archive-memory

Follow [memory policy](../../../ai-governance/MEMORY-POLICY.md). Run this when
`scripts/py/check_memory_store.py` currently exits 3 (over a size limit), or when
the store visibly holds duplicates or stale lessons. A historical periodic log
is a reason to rerun the checker, not to archive an already repaired store.
An exit 1 (integrity error) is fixed directly
first; it does not need a consolidation pass.

1. **Back up.** Copy the whole store to a dated directory outside it, for
   example `tar czf <archive>/memory-<date>.tgz -C <memory-parent> memory`, where
   `<memory-parent>` is the project directory under `~/.claude/projects/`.
   Verify that the archive lists every file.
2. **Inventory.** Read `MEMORY.md`, `ARCHIVE.md` and each active memory. Mark
   each one keep, merge (same topic as another), archive (superseded, about a
   removed system, or now captured in code, a test, a runbook or a skill) or
   delete (wrong). Write that list down before changing anything.
3. **Merge** duplicates into the clearest memory; keep its `name`, combine the
   bodies, and drop the other file and its index line.
4. **Archive** stale memories: move the file to `archive/` and move its index
   line from `MEMORY.md` to `ARCHIVE.md` (link target `archive/<file>.md`).
5. **Delete** wrong memories. Never move or drop a credential or access pointer
   without replacing it; the values themselves live only in protected files.
6. **Re-check.** Apply the coherent merge/archive decisions from the inventory,
   then run `scripts/py/check_memory_store.py`. Fix reported defects and rerun
   until it exits 0; avoid repeated tiny wording trims merely to cross a size
   threshold. Preserve the required goal-close check even after consolidation.

Report what was merged, archived and deleted, the before and after sizes, and
the backup path for restoring. A lesson that turned out to be a repeatable
procedure becomes a skill instead ([skill policy](../../../ai-governance/SKILL-POLICY.md)).
Do not edit another session's in-progress task pointers.
