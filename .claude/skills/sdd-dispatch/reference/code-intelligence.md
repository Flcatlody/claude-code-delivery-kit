# Claude Code intelligence

Use when enabling or diagnosing symbol navigation and edit diagnostics in
terminal sessions. Read the current official
[code-intelligence documentation](https://code.claude.com/docs/en/plugins/code-intelligence.md)
and the selected server's installation requirements before upgrades.

## Installation and scope

1. Back up operator settings and the plugin installation manifest in a private
   directory outside the repository. Preserve unrelated settings and record
   the package versions and previous presence for recovery.
2. Install the language-server binaries in the operator's existing user prefix
   on Claude's startup `PATH`; do not require a system-wide install. For example,
   with npm:

   ```sh
   npm install --global --prefix ~/.local --ignore-scripts --no-audit --no-fund \
     pyright typescript-language-server typescript
   ```

   Pin the versions you verified. A language server can require a matching major
   version of TypeScript; installing an unqualified latest TypeScript can cross
   that compatibility boundary. Recheck the
   [server's requirements](https://github.com/typescript-language-server/typescript-language-server#installing)
   before changing pins.
3. Use `claude plugin install --scope local` with the official Python and
   TypeScript language-server plugins from the main checkout to register the
   canonical project path. This changes ignored operator configuration, not
   tracked files. Check the installation manifest's project path and the effective
   local enablement; a user-wide install or a worktree-local install is not
   automatically the same scope. Keep tracked defaults and unrelated plugins intact.
4. Custom code roles with an explicit `tools` list need `LSP`. Preserve their
   existing read/write boundary. Do not grant all MCP tools to make LSP work.

## Verification

Verify binary versions and installed plugin manifests without `claude -p` or
another paid model probe. The language-server manifests start their servers with
`--stdio`. A nonbillable JSON-RPC probe can initialize a temporary project, open a
small source file and check definition/reference results and diagnostics, then shut
down only the server it started. Keep fixture mistakes outside product source;
verify both an intentional diagnostic and its repair.

Reload plugins or start a fresh normal Claude session as the CLI requests.
On real work verify LSP is available to the selected role, resolves the intended
project source, and uses the appropriate dependencies/interpreter. Inspect
`/plugin` errors when diagnostics are absent. A protocol probe proves server
behavior, not that a running Claude process reloaded the plugin or its role.
For Python, resolve the intended interpreter (the project's virtual environment)
before starting the session/server and put that interpreter's `bin` on that
process's `PATH` when no project interpreter is configured. Avoid global PATH
or tracked host-specific interpreter overrides; missing dependency diagnostics
are not proof of a product defect.

The TypeScript plugin covers JS/TS, not `.vue`; use the established Vue checks
and bounded source search until Vue support is separately configured and tested.
LSP terminal support does not imply cloud support. Keep behavioral tests and
native CI. Compare navigation/repair time and outcome quality on normal work;
installation alone does not establish a token saving.

For recovery, disable/remove only these local plugin entries and newly added
packages, or restore the backed-up fields after checking for later edits. Do not
overwrite unrelated plugin-manifest changes or remove a pre-existing package.
