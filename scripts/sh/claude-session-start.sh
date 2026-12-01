#!/usr/bin/env bash
# Claude Code SessionStart hook: load the `session-start` skill into every new, resumed, cleared or
# compacted session without anyone typing a command.
#
# Register it once in .claude/settings.json (see the hooks section of that file). Claude Code runs
# it with the session's project directory in CLAUDE_PROJECT_DIR and passes the event as JSON on
# stdin; this script answers with exactly one JSON object on stdout:
#
#   {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "..."}}
#
# The context is the skill body (YAML frontmatter stripped) plus live entry probes: current
# branch, a bounded status sample, worktree count and, when configured, the result of a periodic
# memory-store check. Peer worktree paths stay out of the prompt. The context is bounded to 4000
# characters.
#
# Safety contract, covered by scripts/tests/test-claude-session-start.sh:
#   - always exits 0: a broken probe degrades the context, never the session start;
#   - read-only: git runs with optional locks off, nothing is written, no network is touched;
#   - reads no credential or environment-value file; the only files read are SKILL.md and the
#     optional memory check log;
#   - every git call is wrapped in `timeout 5`, and no further git call starts after an 8 s
#     budget, so a hung checkout cannot run the hook into its 30 s limit.
#
# Optional input: MEMORY_CHECK_LOG is the path of a log whose last line carries `exit=<code>` from
# a periodic `scripts/py/check_memory_store.py` run (for example a weekly cron job writing
# `echo "exit=$? at $(date -Is)" >> "$MEMORY_CHECK_LOG"`). When it is unset the memory probe is
# omitted.

command -v timeout >/dev/null 2>&1 || timeout() { shift; "$@"; }

# Last resort when the JSON cannot be built (no python3, interpreter failure): a fixed, valid
# object that tells the session to run the skill by hand.
fallback() {
  printf '%s\n' '{"hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"The SessionStart hook could not build its context. Run the session-start skill manually before the first write."}}'
}

# One git call, bounded in time. Skips quietly once the shared budget is spent.
git_probe() {
  if [ "$SECONDS" -ge 8 ]; then
    return 124
  fi
  GIT_OPTIONAL_LOCKS=0 GIT_TERMINAL_PROMPT=0 timeout 5 git -C "$ROOT" "$@" 2>/dev/null
}

IFS= read -r -d '' BUILD_CONTEXT <<'PYEOF'
import json
import os
import re
import sys

MAX_CHARS = 4000
SKILL_REL = ".claude/skills/session-start/SKILL.md"
SKILL_CAP = 2000
SHARED_BRANCHES = ("main", "master", "production")
CTRL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


def env(name):
    return os.environ.get(name, "")


def clean(text, limit=200):
    text = CTRL.sub("?", text)
    return text if len(text) <= limit else text[: limit - 3] + "..."


def lines_of(name):
    return [line for line in env(name).splitlines() if line.strip()]


root = env("HOOK_ROOT")

# Hook input: only the session source labels the context. Anything else is ignored.
source = ""
try:
    payload = json.loads(env("HOOK_STDIN") or "null")
    if isinstance(payload, dict) and payload.get("source") in ("startup", "resume", "clear", "compact"):
        source = payload["source"]
except Exception:  # invalid JSON, odd types or absurd nesting: the label is optional
    pass

# The skill body without its YAML frontmatter.
skill = None
skill_note = ""
try:
    with open(os.path.join(root, SKILL_REL), encoding="utf-8") as handle:
        text = handle.read()
    match = re.match(r"---[ \t]*\r?\n.*?\r?\n---[ \t]*(?:\r?\n|$)", text, re.S) if text.startswith("---") else None
    skill = CTRL.sub("?", (text[match.end():] if match else text)).strip()
    if len(skill) > SKILL_CAP:
        skill = skill[:SKILL_CAP].rstrip() + "\n[... truncated by the hook; read " + SKILL_REL + " for the rest]"
except (OSError, UnicodeError) as exc:
    skill_note = "(" + SKILL_REL + " could not be read: " + type(exc).__name__ + ")"

# The periodic memory check log: last line, interpreted the way the skill says. Omitted when
# MEMORY_CHECK_LOG is not set.
log_path = env("MEMORY_CHECK_LOG")
memory_line = ""
if log_path:
    try:
        with open(log_path, "rb") as handle:
            handle.seek(0, os.SEEK_END)
            size = handle.tell()
            handle.seek(max(0, size - 4096))
            tail = handle.read().decode("utf-8", "replace")
        last = [row for row in tail.splitlines() if row.strip()]
        if not last:
            memory_line = "memory check log is empty: nothing to act on."
        else:
            shown = clean(last[-1].strip())
            found = re.search(r"\bexit=(\d+)\b", shown)
            code = found.group(1) if found else None
            advice = {
                "0": "the last check passed; this is historical, not a live check.",
                "1": "run scripts/py/check_memory_store.py; fix errors only if the current check still reports them.",
                "3": "run scripts/py/check_memory_store.py; run the `archive-memory` skill only if the current check returns 3.",
            }.get(code)
            if advice is None:
                advice = "no recognised exit code: read the log before relying on the memory store."
            memory_line = "`" + shown + "` -> " + advice
    except FileNotFoundError:
        memory_line = "log not found (the periodic memory check has not written it on this host): nothing to act on."
    except OSError as exc:
        memory_line = "log unreadable (" + type(exc).__name__ + "): nothing to act on."


def build(status_rows):
    git_ok = env("HOOK_GIT_OK") == "1"
    branch = clean(env("HOOK_BRANCH").strip(), 120)
    status = lines_of("HOOK_STATUS")
    worktrees = lines_of("HOOK_WORKTREES")
    out = []
    label = " (session source: " + source + ")" if source else ""
    out.append(
        "The `session-start` skill was auto-loaded by the SessionStart hook"
        + label
        + "; no command is needed (it stays invocable by hand). Relative links in the skill text"
        + " resolve from `.claude/skills/session-start/`."
    )
    out.append("")
    out.append("## session-start skill (" + SKILL_REL + ")")
    out.append("")
    out.append(skill if skill is not None else skill_note)
    out.append("")
    out.append("## Live entry probes (read by the hook; re-run them if the session runs long)")
    out.append("")
    out.append("- Checkout: " + clean(root, 160))
    if not git_ok:
        out.append("- Git: not a Git checkout, or git did not answer in time; branch, status and worktrees are unknown.")
    else:
        out.append("- Current branch: " + (branch if branch else "(unknown)"))
        if branch in SHARED_BRANCHES:
            out.append(
                "- Note: `" + branch + "` is a shared branch."
                " Do not edit here: work in your own worktree and branch."
            )
        if env("HOOK_STATUS_OK") == "1":
            if not status:
                out.append("- `git status --porcelain`: clean (0 entries)")
            else:
                shown = status[:status_rows]
                out.append("- `git status --porcelain`: " + str(len(status)) + (" entry" if len(status) == 1 else " entries") + (", first " + str(len(shown)) + ":" if len(shown) < len(status) else ":"))
                out.extend("    " + clean(row, 120) for row in shown)
        else:
            out.append("- `git status --porcelain`: unavailable")
        if env("HOOK_WORKTREES_OK") == "1":
            out.append("- `git worktree list`: " + str(len(worktrees)) + (" worktree" if len(worktrees) == 1 else " worktrees") + "; inspect paths/ownership only when choosing a workspace.")
        else:
            out.append("- `git worktree list`: unavailable")
    if log_path:
        out.append("- Memory check (MEMORY_CHECK_LOG, last line): " + memory_line)
    return "\n".join(out)


status_rows = 3
context = build(status_rows)
while len(context) > MAX_CHARS and status_rows > 0:
    status_rows = status_rows // 2
    context = build(status_rows)
if len(context) > MAX_CHARS:
    context = context[: MAX_CHARS - 40].rstrip() + "\n[... truncated by the hook]"

print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": context}}))
PYEOF

main() {
  local stdin_json="" sha="" branch="" status="" worktrees="" git_ok=0 status_ok=0 worktrees_ok=0 out=""

  if [ -n "${CLAUDE_PROJECT_DIR:-}" ] && [ -d "$CLAUDE_PROJECT_DIR" ]; then
    ROOT="$CLAUDE_PROJECT_DIR"
  else
    ROOT="$(GIT_OPTIONAL_LOCKS=0 timeout 5 git rev-parse --show-toplevel 2>/dev/null)" || ROOT=""
    if [ -z "$ROOT" ]; then
      ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." 2>/dev/null && pwd -P)" || ROOT="."
    fi
  fi

  # The hook event JSON; tolerate no input, a terminal and invalid JSON.
  if [ ! -t 0 ]; then
    stdin_json="$(timeout 2 head -c 65536 2>/dev/null)" || stdin_json=""
  fi

  if [ "$(git_probe rev-parse --is-inside-work-tree)" = true ]; then
    git_ok=1
    branch="$(git_probe branch --show-current)"
    if [ -z "$branch" ]; then
      sha="$(git_probe rev-parse --short HEAD)"
      [ -n "$sha" ] && branch="(detached HEAD at $sha)"
    fi
    if status="$(git_probe status --porcelain)"; then status_ok=1; else status=""; fi
    if worktrees="$(git_probe worktree list)"; then worktrees_ok=1; else worktrees=""; fi
  fi

  out="$(
    HOOK_ROOT="$ROOT" HOOK_STDIN="$stdin_json" HOOK_BRANCH="$branch" HOOK_STATUS="$status" \
      HOOK_WORKTREES="$worktrees" HOOK_GIT_OK="$git_ok" HOOK_STATUS_OK="$status_ok" \
      HOOK_WORKTREES_OK="$worktrees_ok" timeout 5 python3 -c "$BUILD_CONTEXT" 2>/dev/null
  )" || out=""

  if [ -n "$out" ]; then
    printf '%s\n' "$out"
  else
    fallback
  fi
}

main "$@" || fallback
exit 0
