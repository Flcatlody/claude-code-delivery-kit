#!/usr/bin/env bash
# Offline regression for the SessionStart hook script. Every run uses temp fixtures: no
# real memory log, no network, no service. The script is the one `.claude/settings.json`
# registers; this test pins its output shape, its probes and its degraded paths:
#   - one valid {"hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":...}},
#     exit 0, skill body without frontmatter, live probes, <= 4000 characters;
#   - the session source only labels the context, bad/empty/odd stdin is tolerated;
#   - no .git, missing SKILL.md, unset or wrong CLAUDE_PROJECT_DIR, a missing or odd memory log,
#     a hung git and oversized inputs still end in valid JSON and exit 0.
set -Eeuo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$DIR/../.." && pwd)"
SCRIPT="$ROOT/scripts/sh/claude-session-start.sh"
SKILL_REL=".claude/skills/session-start/SKILL.md"
TMP="$(cd "$(mktemp -d)" && pwd -P)"
trap 'rc=$?; rm -rf "$TMP"; exit $rc' EXIT
pass=0
fail=0
ok() { echo "ok    - $1"; pass=$((pass + 1)); }
no() { echo "FAIL  - $1" >&2; fail=$((fail + 1)); }

# expect <description> <condition...>: a command that must succeed
expect() {
  local what="$1"; shift
  if "$@"; then ok "$what"; else no "$what"; fi
}
has() { [[ "$CTX" == *"$1"* ]]; }
lacks() { [[ "$CTX" != *"$1"* ]]; }

# run_hook <stdin-text> [env args...]: runs the script with a clean hook environment.
# Sets RC, and CTX to the additionalContext (empty when the output is not exactly one valid
# SessionStart object, which JSON_OK records).
run_hook() {
  local input="$1"; shift
  RC=0
  printf '%s' "$input" \
    | env -u CLAUDE_PROJECT_DIR -u MEMORY_CHECK_LOG "$@" bash "$SCRIPT" >"$TMP/out" 2>"$TMP/err" || RC=$?
  JSON_OK=0
  CTX=""
  if CTX="$(python3 - "$TMP/out" <<'PY'
import json, sys
raw = open(sys.argv[1], encoding="utf-8").read()
obj = json.loads(raw)  # trailing text or a second object raises
assert list(obj) == ["hookSpecificOutput"], list(obj)
out = obj["hookSpecificOutput"]
assert set(out) == {"hookEventName", "additionalContext"}, sorted(out)
assert out["hookEventName"] == "SessionStart"
assert isinstance(out["additionalContext"], str) and out["additionalContext"]
sys.stdout.write(out["additionalContext"])
PY
  )"; then JSON_OK=1; fi
}

# The skill body the hook must inject: SKILL.md without its YAML frontmatter.
skill_body() {
  python3 - "$1" <<'PY'
import re, sys
text = open(sys.argv[1], encoding="utf-8").read()
m = re.match(r"---[ \t]*\r?\n.*?\r?\n---[ \t]*(?:\r?\n|$)", text, re.S)
sys.stdout.write((text[m.end():] if m else text).strip())
PY
}

write_skill() {  # write_skill <project dir>
  mkdir -p "$1/.claude/skills/session-start"
  cat > "$1/.claude/skills/session-start/SKILL.md" <<'EOF'
---
name: session-start
description: "FIXTURE-DESCRIPTION-MARKER must never reach the context."
---

# session-start

FIXTURE-SKILL-BODY-MARKER line one.
Second line with `code` and a [link](../../../ai-governance/RULES.md).
EOF
}

git_init() {  # git_init <dir>: a committed fixture repository on branch fixture-main
  git -C "$1" init -q
  git -C "$1" symbolic-ref HEAD refs/heads/fixture-main
  git -C "$1" add -A
  git -C "$1" -c user.name=Fixture -c user.email=fixture@example.invalid -c commit.gpgsign=false \
    commit -q -m fixture
}

MISSING_LOG="$TMP/no-such.log"

expect "the script is an executable bash file" test -x "$SCRIPT" -a "$(head -n 1 "$SCRIPT")" = '#!/usr/bin/env bash'

# ---------------------------------------------------------------------------------------------
# 1. The real checkout: the registered script, the real skill, exit 0.
run_hook '{"hook_event_name":"SessionStart","source":"startup"}' \
  CLAUDE_PROJECT_DIR="$ROOT" MEMORY_CHECK_LOG="$MISSING_LOG"
expect "real checkout: exit 0 and exactly one SessionStart object" test "$RC" = 0 -a "$JSON_OK" = 1
expect "real checkout: stderr is empty" test ! -s "$TMP/err"
expect "real checkout: says the skill was auto-loaded by the hook" has "auto-loaded by the SessionStart hook"
expect "real checkout: labels the session source" has "(session source: startup)"
body="$(skill_body "$ROOT/$SKILL_REL")"
expect "real checkout: carries the whole skill body" has "$body"
expect "real checkout: frontmatter is stripped" lacks "name: session-start"
expect "real checkout: has the live probes section" has "## Live entry probes"
expect "real checkout: names the checkout" has "Checkout: $ROOT"
expect "real checkout: stays within 4000 characters" test "${#CTX}" -le 4000

# ---------------------------------------------------------------------------------------------
# 2. A Git fixture: branch, status count + first 3 rows, worktree count without peer paths.
proj="$TMP/proj"
mkdir -p "$proj"
write_skill "$proj"
git_init "$proj"
for i in $(seq -w 1 45); do : > "$proj/untracked-$i.txt"; done
git -C "$proj" worktree add -q "$TMP/side" -b side
run_hook '{"source":"resume"}' CLAUDE_PROJECT_DIR="$proj" MEMORY_CHECK_LOG="$MISSING_LOG"
expect "fixture: exit 0 and valid JSON" test "$RC" = 0 -a "$JSON_OK" = 1
expect "fixture: current branch" has "Current branch: fixture-main"
expect "fixture: status count" has "45 entries, first 3:"
expect "fixture: shows the third untracked row" has "?? untracked-03.txt"
expect "fixture: truncates after 3 rows" lacks "untracked-04.txt"
expect "fixture: worktree list has both worktrees" has "2 worktrees"
expect "fixture: peer paths are omitted from the context" lacks "$TMP/side"
expect "fixture: directs ownership inspection when needed" has "inspect paths/ownership"
expect "fixture: skill body present" has "FIXTURE-SKILL-BODY-MARKER line one."
expect "fixture: skill frontmatter absent" lacks "FIXTURE-DESCRIPTION-MARKER"
expect "fixture: source label" has "(session source: resume)"

run_hook '{"source":"compact"}' CLAUDE_PROJECT_DIR="$TMP/side" MEMORY_CHECK_LOG="$MISSING_LOG"
expect "linked worktree: its own branch" has "Current branch: side"
expect "linked worktree: clean status" has "clean (0 entries)"
git -C "$TMP/side" checkout -q --detach
run_hook '' CLAUDE_PROJECT_DIR="$TMP/side" MEMORY_CHECK_LOG="$MISSING_LOG"
expect "detached HEAD is named" has "Current branch: (detached HEAD at "

# ---------------------------------------------------------------------------------------------
# 3. stdin: the source only labels the context; anything odd is tolerated.
for src in startup resume clear compact; do
  run_hook "{\"source\":\"$src\"}" CLAUDE_PROJECT_DIR="$proj" MEMORY_CHECK_LOG="$MISSING_LOG"
  expect "source $src labels the context" has "(session source: $src)"
done
odd_inputs=(
  "empty|"
  "blank|   "
  "invalid JSON|{not json"
  "array|[1,2]"
  "null|null"
  "numeric source|{\"source\":7}"
  "unknown source|{\"source\":\"evil INJECTED-TEXT\"}"
  "list source|{\"source\":[\"startup\"]}"
  "binary|$(printf '\377\376INJECTED-TEXT')"
)
for entry in "${odd_inputs[@]}"; do
  name="${entry%%|*}"
  run_hook "${entry#*|}" CLAUDE_PROJECT_DIR="$proj" MEMORY_CHECK_LOG="$MISSING_LOG"
  expect "stdin $name: exit 0 and valid JSON" test "$RC" = 0 -a "$JSON_OK" = 1
  expect "stdin $name: no source label" lacks "session source:"
  expect "stdin $name: stdin text is never copied" lacks "INJECTED-TEXT"
done
RC=0; "$SCRIPT" < /dev/null > "$TMP/out" 2>/dev/null || RC=$?
expect "stdin from /dev/null: exit 0" test "$RC" = 0

# ---------------------------------------------------------------------------------------------
# 4. Degraded runs.
nogit="$TMP/nogit"
mkdir -p "$nogit"
write_skill "$nogit"
run_hook '{"source":"startup"}' CLAUDE_PROJECT_DIR="$nogit" GIT_CEILING_DIRECTORIES="$TMP" \
  MEMORY_CHECK_LOG="$MISSING_LOG"
expect "no .git: exit 0 and valid JSON" test "$RC" = 0 -a "$JSON_OK" = 1
expect "no .git: says it is not a Git checkout" has "not a Git checkout"
expect "no .git: still carries the skill body" has "FIXTURE-SKILL-BODY-MARKER line one."
expect "no .git: reports no branch" lacks "Current branch:"

noskill="$TMP/noskill"
mkdir -p "$noskill"
: > "$noskill/file.txt"
git_init "$noskill"
run_hook '{"source":"startup"}' CLAUDE_PROJECT_DIR="$noskill" MEMORY_CHECK_LOG="$MISSING_LOG"
expect "missing SKILL.md: exit 0 and valid JSON" test "$RC" = 0 -a "$JSON_OK" = 1
expect "missing SKILL.md: says so" has "could not be read"
expect "missing SKILL.md: probes still run" has "Current branch: fixture-main"

# CLAUDE_PROJECT_DIR unset: the Git top level of the working directory.
mkdir -p "$proj/sub/dir"
RC=0
(cd "$proj/sub/dir" && printf '%s' '{"source":"startup"}' \
  | env -u CLAUDE_PROJECT_DIR MEMORY_CHECK_LOG="$MISSING_LOG" bash "$SCRIPT" >"$TMP/out" 2>/dev/null) || RC=$?
CTX="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["hookSpecificOutput"]["additionalContext"])' "$TMP/out")"
expect "no CLAUDE_PROJECT_DIR: uses the Git top level" has "Checkout: $proj"
expect "no CLAUDE_PROJECT_DIR: exit 0" test "$RC" = 0

# CLAUDE_PROJECT_DIR set to a directory that does not exist: same fallback.
RC=0
(cd "$proj/sub" && printf '' \
  | env CLAUDE_PROJECT_DIR="$TMP/does-not-exist" MEMORY_CHECK_LOG="$MISSING_LOG" bash "$SCRIPT" >"$TMP/out" 2>/dev/null) || RC=$?
CTX="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["hookSpecificOutput"]["additionalContext"])' "$TMP/out")"
expect "bad CLAUDE_PROJECT_DIR: falls back to the Git top level" has "Checkout: $proj"

# Neither CLAUDE_PROJECT_DIR nor a Git checkout: the script's own ../..
own="$TMP/own"
mkdir -p "$own/scripts/sh" "$TMP/elsewhere"
cp "$SCRIPT" "$own/scripts/sh/claude-session-start.sh"
write_skill "$own"
RC=0
(cd "$TMP/elsewhere" && printf '' \
  | env -u CLAUDE_PROJECT_DIR GIT_CEILING_DIRECTORIES="$TMP" MEMORY_CHECK_LOG="$MISSING_LOG" \
    bash "$own/scripts/sh/claude-session-start.sh" >"$TMP/out" 2>/dev/null) || RC=$?
CTX="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["hookSpecificOutput"]["additionalContext"])' "$TMP/out")"
expect "no project dir, no Git: uses the script's own root" has "Checkout: $own"
expect "no project dir, no Git: carries that root's skill" has "FIXTURE-SKILL-BODY-MARKER line one."
expect "no project dir, no Git: exit 0" test "$RC" = 0

# ---------------------------------------------------------------------------------------------
# 5. The memory check log, interpreted as the skill says.
log="$TMP/memory.log"
log_case() {  # log_case <description> <expected fragment> -- the log file is already written
  run_hook '' CLAUDE_PROJECT_DIR="$proj" MEMORY_CHECK_LOG="$log"
  expect "memory log, $1: exit 0 and valid JSON" test "$RC" = 0 -a "$JSON_OK" = 1
  expect "memory log, $1: $2" has "$2"
}
run_hook '' CLAUDE_PROJECT_DIR="$proj" MEMORY_CHECK_LOG="$MISSING_LOG"
expect "memory log missing: noted, nothing to act on" has "log not found"
printf 'INFO noise\nexit=1 at earlier\nmemory store: 1 active\nexit=0 at 2026-01-09T10:00:00+00:00\n' > "$log"
log_case "last line exit=0" "the last check passed; this is historical"
expect "memory log exit=0: shows the line itself" has '`exit=0 at 2026-01-09T10:00:00+00:00`'
printf 'exit=0 at earlier\nERROR bad index line\nexit=1 at 2026-01-09T10:00:00+00:00\n' > "$log"
log_case "last line exit=1" "fix errors only if the current check still reports them"
printf 'exit=1 at earlier\nexit=3 at 2026-01-09T10:00:00+00:00\n\n\n' > "$log"
log_case "last line exit=3" "run the \`archive-memory\` skill"
expect "stale memory failure cannot directly trigger archival" has "only if the current check returns 3"
printf 'exit=7 at x\n' > "$log"
log_case "unknown exit code" "no recognised exit code"
printf 'just words, no marker\n' > "$log"
log_case "no exit marker" "no recognised exit code"
: > "$log"
log_case "empty file" "memory check log is empty"
mkdir -p "$TMP/logdir"
log="$TMP/logdir"
log_case "unreadable (a directory)" "log unreadable"
log="$TMP/big.log"
python3 -c '
import sys
for i in range(6000):
    sys.stdout.write("padding line %05d " % i + "y" * 100 + "\n")
sys.stdout.write("exit=3 at the end\n")' > "$log"
log_case "a log far larger than the tail window" "run the \`archive-memory\` skill"

# ---------------------------------------------------------------------------------------------
# 6. Bounds: a huge skill, long rows and many entries still fit 4000 characters.
big="$TMP/big"
mkdir -p "$big/.claude/skills/session-start"
{
  printf -- '---\nname: session-start\ndescription: "Big fixture skill for the bound test."\n---\n\n# session-start\n\n'
  python3 -c 'print(("BIGBODY filler text that repeats. " * 40 + "\n") * 40)'
  echo "BIG-SKILL-TAIL-MARKER"
} > "$big/.claude/skills/session-start/SKILL.md"
git_init "$big"
longname="$(printf 'n%.0s' $(seq 1 100))"
for i in $(seq -w 1 120); do : > "$big/${longname}-$i.txt"; done
run_hook '{"source":"startup"}' CLAUDE_PROJECT_DIR="$big" MEMORY_CHECK_LOG="$MISSING_LOG"
expect "bounds: exit 0 and valid JSON" test "$RC" = 0 -a "$JSON_OK" = 1
expect "bounds: at most 4000 characters (got ${#CTX})" test "${#CTX}" -le 4000
expect "bounds: the oversized skill is marked truncated" has "truncated by the hook"
expect "bounds: the tail of the skill is cut" lacks "BIG-SKILL-TAIL-MARKER"
expect "bounds: the status count survives" has "120 entries"
expect "bounds: the memory probe survives" has "Memory check ("

# ---------------------------------------------------------------------------------------------
# 7. A hung git ends at the 5 s timeout and still answers; no network or secret access exists.
fake="$TMP/fakebin"
mkdir -p "$fake"
printf '#!/bin/sh\nexec sleep 30\n' > "$fake/git"
chmod 0755 "$fake/git"
started=$SECONDS
run_hook '{"source":"startup"}' PATH="$fake:$PATH" CLAUDE_PROJECT_DIR="$proj" MEMORY_CHECK_LOG="$MISSING_LOG"
elapsed=$((SECONDS - started))
expect "hung git: exit 0 and valid JSON" test "$RC" = 0 -a "$JSON_OK" = 1
expect "hung git: finishes well under the 30 s hook timeout (took ${elapsed}s)" test "$elapsed" -le 20
expect "hung git: reports the probes as unknown" has "git did not answer in time"
expect "hung git: still carries the skill" has "FIXTURE-SKILL-BODY-MARKER line one."

forbidden='curl|wget|\bssh\b|\bscp\b|psql|\bnc\b|\.env\b|TOKEN|PASSWORD|SECRET'
hits="$(grep -nE "$forbidden" "$SCRIPT" || true)"
expect "script text names no network client, env file or credential${hits:+ ($hits)}" test -z "$hits"
expect "script never enables errexit (it must always exit 0)" \
  bash -c '! grep -nE "^[[:space:]]*set[[:space:]]+-[A-Za-z]*e" "$1"' _ "$SCRIPT"

# ---------------------------------------------------------------------------------------------
# 8. Optional probes: no memory probe when MEMORY_CHECK_LOG is unset; shared branches are flagged.
run_hook '{"source":"startup"}' CLAUDE_PROJECT_DIR="$proj"
expect "unset memory log: exit 0 and valid JSON" test "$RC" = 0 -a "$JSON_OK" = 1
expect "unset memory log: the memory probe is omitted" lacks "Memory check ("
expect "feature branch: no shared-branch note" lacks "is a shared branch"
sharedproj="$TMP/shared"
mkdir -p "$sharedproj"
write_skill "$sharedproj"
git_init "$sharedproj"
git -C "$sharedproj" branch -m main
run_hook '{"source":"startup"}' CLAUDE_PROJECT_DIR="$sharedproj"
expect "main branch: flagged as shared" has "\`main\` is a shared branch"

echo
echo "$pass passed, $fail failed"
[[ "$fail" == 0 ]]
