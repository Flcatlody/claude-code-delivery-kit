# Investigating Claude Code token usage

Use for a usage regression or a proposed context, effort or cache-TTL change.
Read the relevant time window from `~/.claude/projects/**/*.jsonl` locally;
do not send transcripts or credentials to an external analyzer. `/usage` also
has day/week attribution on supported Claude Code versions. Avoid `/insights`
for a token-free audit: it makes model calls.

## Offline report

This kit does not ship an analyzer; if you write one, keep it a read-only
standard-library script over the local JSONL and adjacent role metadata. It should
emit usage counters and hashed source keys, never prompts, commands, results or
metadata descriptions. Hash each source key from the path relative to a fixed
`--root` (the project directory under `~/.claude/projects/`), so comparisons keep
the same keys. Report diagnostics: unreadable, malformed or missing-ID records limit
completeness. Make the time window start-inclusive and end-exclusive; a streamed
request crossing an edge contains only the usage recorded inside the window. It
makes no model or network calls and changes no transcript.

Compare similar completed tasks using tokens, exact-candidate count, rework,
completion time and required quality evidence from the forge. Do not treat fewer
questions or reviews as a win without checking why they occurred. Freeze a
baseline and compare subsequent natural work; do not manufacture paid benchmark
requests while usage is exhausted.

For an optimization pilot, use the next 5-10 comparable natural tasks as an
initial observation set, not a statistically conclusive benchmark. In existing
issue/PR evidence retain the accepted behavior, failed acceptance checks and
repair cycles, first working behavior and total elapsed time, human intervention
and CI wait separately, and the token categories below. Reconcile actual
model/effort with intended role defaults and explicit call overrides before
changing routing. Change one mechanism at a time where practical; retain or
revert it based on quality and total task cost/time, including repairs.

To attribute usage to a task, filter on the record's exact session ID across the
main and worker files before deduplication, and combine it with the task's time
window. Keep the project root rather than its session subdirectory, which omits
the sibling main file. Records without an ID (compactions, for example) are
excluded and diagnosed; do not guess ownership from filenames. One session can
contain several goals; new fork/resume IDs need explicit separate attribution. A
time window alone can include concurrent unrelated work. Report unknown
attribution and unmeasured outcomes rather than filling them in. Use existing
reports; no extra tracker, hook or quota-consuming replay is needed.

## Count requests without replay inflation

- Select by each record's timestamp, not file modification time.
- Count top-level assistant messages, including subagent files, and deduplicate
  globally by `message.id`. Streaming content blocks and forked transcripts can
  repeat the same usage. Keep the final cumulative counters (or their maximum),
  never add counters for each block or nested progress copy.
- Exclude synthetic error messages from successful-request counts. Report
  `input_tokens`, `cache_creation_input_tokens`, `cache_read_input_tokens` and
  `output_tokens` separately. Recorded thinking tokens are part of output, not
  another amount to add. Cached reads include repeated history; their raw total
  is not a subscription quota percentage or a bill.
- Attribute by actual `message.model`, recorded effort and subagent metadata;
  do not infer them from the lead's prompt. Compare long worker lifetimes,
  context sizes, per-finding fan-out, repeated scans and polling turns.
- Inspect `compact_boundary` events and the recorded Claude Code version.
  Role-level `autoCompactWindow` needs a recent version. A current settings file
  does not prove which settings applied to an older session.

## Choose changes from observed causes

Apply the controls in [TOOLING](../../../../ai-governance/TOOLING.md), preserve
unrelated settings, and back up operator settings before editing them. Validate
JSON, declared model/effort/window choices and scope precedence without making a
paid `claude -p` probe. Restart sessions to reload startup controls and compare
the next real task with the baseline; do not promise an unmeasured savings rate.

For cache expiry, compare consecutive unique requests in the same worker. A
large cache write after an idle gap with very little cache read can indicate a
rebuild. Exclude compaction and major context changes; distinguish gaps between
five minutes and one hour from gaps longer than one hour. A one-hour TTL only
helps the former, and its higher write rate applies to new content too.
Evaluate by role after fixing oversized contexts. Do not globally raise TTL
from a few expensive misses, or send keepalive model requests to warm a cache.
Align large writes with `compact_boundary` timestamps before attributing them
to expiry: compaction replaces conversation history and rebuilds that cache
layer even when the preceding request was within five minutes. A high cache-read
share does not make repeated requests, cache writes or generated output free.

For repeated reads, compare the same worker's tool IDs, source sections and
returned content, then inspect the continuation summaries around compaction.
Preserved findings can coexist with a continuation plan that repeats prior
reading; do not infer wholesale memory loss or blame every reread on compaction.
Retain the verified decisions, specific missing facts and next edit/check in the
existing summary, following [sdd-dispatch](../SKILL.md). Recheck changed sources
and missing evidence without replaying the whole investigation.

## Audit instruction and tool-result overhead

Inspect the active CLAUDE.md import chain, user/project rules, hooks, auto-memory
index and enabled plugin descriptions. Preserve useful capabilities and security
checks; archived policy copies and conflicting plugin pipelines are better
targets than lowering model capability or omitting project instructions.

Deduplicate tool calls by `tool_use.id` across replayed/streamed records. Separate
text-result characters from images, and report hook/instruction attachment sizes
as characters/bytes, not billed tokens. A command mentioning several policy files
may return other content too; its output size is not the exact cost of one file.
Repeated reads across workers are not proof of a loop, and a plugin's installed
instructions do not prove that its command ran.

Installed/enabled plugins do not prove their full tool definitions were loaded.
In the next normal session inspect `/context` for deferred/on-demand tools and
the affected role's allowed tools. Current Claude defaults defer MCP tools;
the 10% threshold belongs to `ENABLE_TOOL_SEARCH=auto`, not the unset default.
Check actual scope/provider behavior before changing a working setting. Tool
search does not reduce large result bodies: filter those locally while retaining
failure details and the original source for drill-down.

Compare old/new hook output against the same checkout and preserve source labels,
ownership/dirty signals, fallback behavior and probe timeouts. Treat cron results
as historical: confirm a nonzero memory-check result before taking maintenance
action. When splitting a large skill, preserve the commands and ordering in
stage-specific references and validate their links. Native imports avoid manual
read turns but do not make the imported text free; report the combined bootstrap
size and measure actual task quality, duration and usage on subsequent real work.

Authoritative references:
- [Context windows and settings precedence](https://code.claude.com/docs/en/model-config#set-the-auto-compact-window)
- [Subagent effort, nesting and concurrency](https://code.claude.com/docs/en/sub-agents)
- [Prompt-cache lifetime and write tradeoffs](https://code.claude.com/docs/en/prompt-caching#cache-lifetime)
- [Usage attribution and long-session costs](https://code.claude.com/docs/en/costs)
- [Native imports and instruction loading](https://code.claude.com/docs/en/memory#import-additional-files)
- [MCP deferred tool loading](https://code.claude.com/docs/en/mcp#configure-tool-search)
