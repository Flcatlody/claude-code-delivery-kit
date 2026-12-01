"""Offline tests for scripts/py/check_memory_store.py.

Every case builds its own store in a temporary directory and runs the checker
as a subprocess with HOME pointed at that directory, so the real memory store
is never read. Runnable as `python scripts/tests/test_check_memory_store.py`.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHECKER = ROOT / "scripts/py/check_memory_store.py"
DASH = "—"

# Secret-shaped fixtures are assembled at runtime so no literal of them sits in
# this tracked file for the repo's own secret scanner to trip over.
# name -> (line text, distinctive fragment that must never be echoed)
SECRETS = {
    "private-key-header": ("-----BEGIN " + "RSA PRIVATE KEY-----", "RSA PRIVATE KEY"),
    "github-token": ("ghp_" + "a1B2c3D4e5F6g7H8i9J0k1", "a1B2c3D4e5F6g7H8i9J0k1"),
    "api-key-sk": ("sk-" + "Zy9x8w7v6u5t4s3r2q1p0o", "Zy9x8w7v6u5t4s3r2q1p0o"),
    "aws-access-key-id": ("AKIA" + "ABCDEFGHIJKLMNOP", "ABCDEFGHIJKLMNOP"),
    "credential-assignment": ("pass" + "word: hunter2hunter2", "hunter2hunter2"),
}


def memory_text(name="alpha", description='"A note."', kind="feedback", body="Body.\n"):
    return (
        f"---\nname: {name}\ndescription: {description}\n"
        f"metadata:\n  type: {kind}\n---\n\n{body}"
    )


class StoreCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="memory-store-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.store = self.home / "store"
        self.store.mkdir()

    def add(self, name, text=None, *, archive=False, link=True, hook=None, target=None):
        base = self.store / "archive" if archive else self.store
        base.mkdir(exist_ok=True)
        content = memory_text(name) if text is None else text
        (base / f"{name}.md").write_text(content, encoding="utf-8")
        if link:
            index = self.store / ("ARCHIVE.md" if archive else "MEMORY.md")
            path = target or (f"archive/{name}.md" if archive else f"{name}.md")
            hook = f" {DASH} a hook" if hook is None else hook
            with index.open("a", encoding="utf-8") as handle:
                handle.write(f"- [{name}]({path}){hook}\n")

    def write_index(self, text, name="MEMORY.md"):
        (self.store / name).write_text(text, encoding="utf-8")

    def run_checker(self, *args, store=True, cwd=None):
        cmd = [sys.executable, str(CHECKER)]
        if store:
            cmd += ["--store", str(self.store)]
        env = {
            **os.environ,
            "HOME": str(self.home),
            # Keep the project-root lookup inside the fixture: never find a Git
            # repository that happens to enclose the system temp directory.
            "GIT_CEILING_DIRECTORIES": str(self.home.parent),
        }
        return subprocess.run(
            [*cmd, *args],
            capture_output=True,
            text=True,
            env=env,
            check=False,
            cwd=cwd,
        )

    def expect(self, code, *args):
        result = self.run_checker(*args)
        self.assertEqual(
            result.returncode,
            code,
            f"stdout={result.stdout!r} stderr={result.stderr!r}",
        )
        return result.stdout + result.stderr

    def snapshot(self):
        return {
            str(p.relative_to(self.home)): (p.read_bytes(), p.stat().st_mtime_ns)
            for p in sorted(self.home.rglob("*"))
            if p.is_file()
        }


class CleanStores(StoreCase):
    def test_clean_store_exits_zero(self):
        self.add("alpha")
        self.add("beta")
        out = self.expect(0)
        self.assertIn("memory store: 2 active, 0 archived", out)
        self.assertIn("status=ok", out)
        self.assertNotIn("ERROR", out)

    def test_empty_store_exits_zero(self):
        out = self.expect(0)
        self.assertIn("memory store: 0 active, 0 archived, 0 bytes active", out)
        self.assertIn("status=ok", out)

    def test_empty_index_only_exits_zero(self):
        self.write_index("")
        self.expect(0)

    def test_default_store_path_follows_the_working_directory(self):
        project = self.home / "my.project_dir"
        project.mkdir()
        slug = re.sub(r"[^A-Za-z0-9]", "-", str(project.resolve()))
        default = self.home / ".claude/projects" / slug / "memory"
        default.mkdir(parents=True)
        (default / "alpha.md").write_text(memory_text(), encoding="utf-8")
        (default / "MEMORY.md").write_text(
            f"- [Alpha](alpha.md) {DASH} hook\n", encoding="utf-8"
        )
        result = self.run_checker(store=False, cwd=project)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("1 active", result.stdout)

    def default_store_for(self, root):
        slug = re.sub(r"[^A-Za-z0-9]", "-", str(Path(root).resolve()))
        default = self.home / ".claude/projects" / slug / "memory"
        default.mkdir(parents=True)
        (default / "alpha.md").write_text(memory_text(), encoding="utf-8")
        (default / "MEMORY.md").write_text(
            f"- [Alpha](alpha.md) {DASH} hook\n", encoding="utf-8"
        )
        return default

    def git(self, cwd, *args):
        subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
            cwd=cwd,
            check=True,
            capture_output=True,
            env={
                **os.environ,
                "HOME": str(self.home),
                "GIT_CEILING_DIRECTORIES": str(self.home.parent),
            },
        )

    def test_default_store_is_found_from_a_subdirectory_of_a_git_repo(self):
        repo = self.home / "my-repo"
        sub = repo / "scripts" / "deep"
        sub.mkdir(parents=True)
        self.git(repo, "init", "-q")
        self.default_store_for(repo)
        for cwd in (repo, repo / "scripts", sub):
            with self.subTest(cwd=str(cwd.relative_to(self.home))):
                result = self.run_checker(store=False, cwd=cwd)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("1 active", result.stdout)

    def test_default_store_is_shared_with_a_linked_worktree(self):
        repo = self.home / "main-checkout"
        repo.mkdir()
        self.git(repo, "init", "-q")
        self.git(repo, "commit", "-q", "--allow-empty", "-m", "init")
        worktree = self.home / "linked-checkout"
        self.git(repo, "worktree", "add", "-q", "-b", "topic", str(worktree))
        self.default_store_for(repo)
        result = self.run_checker(store=False, cwd=worktree)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("1 active", result.stdout)

    def test_store_flag_expands_tilde(self):
        custom = self.home / "custom"
        custom.mkdir()
        result = self.run_checker("--store", "~/custom", store=False)
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_index_format_variants(self):
        self.add("alpha", link=False)
        self.add("beta", link=False)
        self.add("gamma", link=False)
        self.write_index(
            f"- [Alpha](alpha.md) {DASH} em dash hook\n"
            "\n"
            "- [Beta](beta.md) - hyphen hook\n"
            "- [Gamma](gamma.md)\n"
        )
        self.expect(0)

    def test_non_markdown_files_are_ignored(self):
        self.add("alpha")
        (self.store / "notes.txt").write_text("not a memory\n", encoding="utf-8")
        self.expect(0)

    def test_crlf_memory_and_index_are_clean(self):
        self.add("alpha", link=False, text=memory_text().replace("\n", "\r\n"))
        self.write_index(f"- [Alpha](alpha.md) {DASH} hook\r\n")
        self.expect(0)

    def test_block_scalar_description_and_legacy_type(self):
        text = "---\nname: alpha\ndescription: >-\n  one # two\n  three\ntype: user\n---\nB\n"
        self.add("alpha", text=text)
        self.expect(0)

    def test_checker_does_not_modify_the_store(self):
        self.add("alpha")
        self.add("beta", text=memory_text("beta", kind="bogus"))
        (self.store / "ARCHIVE.md").write_text("junk\n", encoding="utf-8")
        before = self.snapshot()
        self.expect(1)
        self.expect(1, "--json")
        self.assertEqual(self.snapshot(), before)


class StoreLevelErrors(StoreCase):
    def test_missing_store_directory_is_a_usage_error(self):
        out = self.expect(2, "--store", str(self.home / "nope"))
        self.assertIn("no such store directory", out)
        self.assertNotIn("ERROR", out)

    def test_missing_default_store_names_the_project_path(self):
        project = self.home / "fresh-project"
        project.mkdir()
        result = self.run_checker(store=False, cwd=project)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("fresh-project", result.stderr)
        self.assertIn("no such store directory", result.stderr)

    def test_missing_store_in_json_mode_reports_usage(self):
        result = self.run_checker("--json", "--store", str(self.home / "nope"))
        self.assertEqual(result.returncode, 2, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["status"], "usage")
        self.assertEqual(report["exit_code"], 2)

    def test_store_path_is_a_file(self):
        target = self.home / "file"
        target.write_text("x", encoding="utf-8")
        out = self.expect(2, "--store", str(target))
        self.assertIn("not a directory", out)

    def test_index_missing_while_memories_exist(self):
        self.add("alpha", link=False)
        out = self.expect(1)
        self.assertIn("ERROR MEMORY.md: missing", out)
        self.assertNotIn("orphan", out)


class IndexErrors(StoreCase):
    def test_broken_link(self):
        self.add("alpha")
        self.add("ghost", link=True)
        (self.store / "ghost.md").unlink()
        out = self.expect(1)
        self.assertIn("ERROR MEMORY.md:2: broken link: ghost.md", out)

    def test_orphan_active_file(self):
        self.add("alpha")
        self.add("beta", link=False)
        out = self.expect(1)
        self.assertIn("ERROR beta.md: orphan", out)

    def test_malformed_index_lines(self):
        self.add("alpha", link=False)
        cases = {
            "heading": "# Memory index\n",
            "prose": "alpha is a memory\n",
            "no link": "- alpha.md - hook\n",
            "dangling dash": "- [A](alpha.md) -\n",
            "dangling em dash": f"- [A](alpha.md) {DASH}\n",
            "star bullet": "* [A](alpha.md)\n",
            "space in target": "- [A](my file.md)\n",
        }
        for label, line in cases.items():
            with self.subTest(label):
                self.write_index(f"- [A](alpha.md)\n{line}")
                out = self.expect(1)
                self.assertIn("ERROR MEMORY.md:2: not an index line", out)

    def test_link_target_escaping_the_store(self):
        (self.home / "outside.md").write_text(memory_text("outside"), encoding="utf-8")
        self.write_index("- [X](../outside.md)\n")
        out = self.expect(1)
        self.assertIn("outside the store", out)

    def test_malformed_line_does_not_echo_its_content(self):
        value = SECRETS["github-token"][0]
        self.write_index(f"free text {value}\n")
        out = self.expect(1)
        self.assertNotIn(value, out)


class FrontmatterErrors(StoreCase):
    def check_bad(self, text, snippet):
        self.add("alpha", text=text)
        out = self.expect(1)
        self.assertIn("ERROR alpha.md", out)
        self.assertIn(snippet, out)

    def test_each_frontmatter_failure(self):
        cases = {
            "no frontmatter": ("Just text.\n", "frontmatter missing"),
            "empty file": ("", "frontmatter missing"),
            "unterminated": (
                "---\nname: alpha\ndescription: d\ntype: user\nBody\n",
                "frontmatter unterminated",
            ),
            "missing type": (
                "---\nname: alpha\ndescription: d\nmetadata:\n  node_type: x\n---\n",
                "type missing",
            ),
            "invalid type": (memory_text(kind="episodic"), "type must be one of"),
            "empty type": (memory_text(kind='""'), "type missing"),
            "name missing": (
                "---\ndescription: d\ntype: user\n---\n",
                "name missing",
            ),
            "name uppercase": (memory_text(name="Alpha"), "name must match"),
            "name underscore": (memory_text(name="al_pha"), "name must match"),
            "name leading hyphen": (memory_text(name="-alpha"), "name must match"),
            "name double hyphen": (memory_text(name="al--pha"), "name must match"),
            "name with space": (memory_text(name='"al pha"'), "name must match"),
            "description missing": (
                "---\nname: alpha\ntype: user\n---\n",
                "description missing or empty",
            ),
            "description empty": (
                memory_text(description='""'),
                "description missing or empty",
            ),
            "description blank": (
                memory_text(description=""),
                "description missing or empty",
            ),
            "description comment only": (
                memory_text(description="# nothing"),
                "description missing or empty",
            ),
            "description unquoted hash": (
                memory_text(description="issue #12 was fixed"),
                "unquoted and contains ' #'",
            ),
            "description unterminated quote": (
                memory_text(description='"never closed'),
                "description is malformed",
            ),
        }
        for label, (text, snippet) in cases.items():
            with self.subTest(label):
                self.setUp()
                self.check_bad(text, snippet)

    def test_quoted_description_may_contain_hash(self):
        self.add("alpha", text=memory_text(description='"issue #12 was fixed"'))
        self.expect(0)

    def test_hash_without_leading_space_is_plain_text(self):
        self.add("alpha", text=memory_text(description="C# and F#"))
        self.expect(0)

    def test_trailing_comment_after_quoted_description(self):
        self.add("alpha", text=memory_text(description='"quoted" # note'))
        self.expect(0)

    def test_top_level_type_is_accepted(self):
        text = "---\nname: alpha\ndescription: old format\ntype: reference\n---\n"
        self.add("alpha", text=text)
        self.expect(0)

    def test_metadata_type_wins_over_top_level_type(self):
        text = "---\nname: alpha\ndescription: d\ntype: bogus\nmetadata:\n  type: user\n---\n"
        self.add("alpha", text=text)
        self.expect(0)

    def test_extra_metadata_keys_are_tolerated(self):
        text = (
            "---\nname: alpha\ndescription: d\nmetadata:\n  node_type: memory\n"
            "  type: project\n  originSessionId: abc-123\n"
            "  modified: 2026-01-05T13:15:31.657Z\n---\n"
        )
        self.add("alpha", text=text)
        self.expect(0)

    def test_all_four_types_are_valid(self):
        for kind in ("user", "feedback", "project", "reference"):
            self.add(f"mem-{kind}", text=memory_text(f"mem-{kind}", kind=kind))
        self.expect(0)

    def test_duplicate_name_within_active(self):
        self.add("alpha")
        self.add("beta", text=memory_text("alpha"))
        out = self.expect(1)
        self.assertIn("ERROR beta.md:2: duplicate name alpha (also in alpha.md)", out)

    def test_duplicate_name_across_active_and_archive(self):
        self.add("alpha")
        self.add("old", text=memory_text("alpha"), archive=True)
        out = self.expect(1)
        self.assertIn("duplicate name alpha", out)
        self.assertIn("archive/old.md", out)


class SecretErrors(StoreCase):
    def secret_store(self, line):
        body = f"First line.\nLeak: {line}\n"
        text = memory_text(body=body)
        self.add("alpha", text=text)
        return text.split("\n").index(f"Leak: {line}") + 1

    def test_each_secret_pattern_is_reported_without_its_value(self):
        for name, (line, fragment) in SECRETS.items():
            with self.subTest(name):
                self.setUp()
                number = self.secret_store(line)
                out = self.expect(1)
                self.assertIn(
                    f"ERROR alpha.md:{number}: secret-like content ({name})", out
                )
                self.assertNotIn(fragment, out)
                self.assertNotIn(line, out)
                as_json = self.expect(1, "--json")
                self.assertNotIn(fragment, as_json)

    def test_credential_pattern_is_case_insensitive(self):
        self.secret_store("TOK" + "EN = abcdef123456")
        self.assertIn("(credential-assignment)", self.expect(1))

    def test_short_credential_values_and_prose_are_not_secrets(self):
        self.add("alpha", text=memory_text(body="token: abc\nTokens are cheap.\n"))
        self.expect(0)

    def test_secret_in_index_and_archive_is_found(self):
        self.add("alpha", hook=f" {DASH} {SECRETS['github-token'][0]}")
        self.add(
            "old", archive=True, text=memory_text("old", body=SECRETS["api-key-sk"][0])
        )
        out = self.expect(1)
        self.assertIn("ERROR MEMORY.md:1: secret-like content (github-token)", out)
        self.assertIn("ERROR archive/old.md:", out)
        self.assertIn("(api-key-sk)", out)


class Consolidation(StoreCase):
    def sized(self, name, size):
        text = memory_text(name)
        return text + "x" * (size - len(text.encode()))

    def test_index_line_threshold_at_the_default(self):
        for n in range(150):
            self.add(f"memory-{n:03d}")
        self.expect(0)
        self.add("memory-150")
        out = self.expect(3)
        self.assertIn(
            "CONSOLIDATE MEMORY.md: 151 lines exceeds --index-max-lines 150", out
        )
        self.assertIn("status=consolidate", out)

    def test_index_line_flag(self):
        self.add("alpha")
        self.add("beta")
        self.add("gamma")
        self.expect(0, "--index-max-lines", "3")
        self.assertIn("--index-max-lines 2", self.expect(3, "--index-max-lines", "2"))

    def test_index_bytes_flag(self):
        self.add("alpha")
        self.expect(0, "--index-max-bytes", "1000")
        self.assertIn("--index-max-bytes 10", self.expect(3, "--index-max-bytes", "10"))

    def test_file_size_threshold_at_the_default(self):
        self.add("alpha", text=self.sized("alpha", 6144))
        self.expect(0)
        self.add("beta", text=self.sized("beta", 6145))
        out = self.expect(3)
        self.assertIn(
            "CONSOLIDATE beta.md: 6145 bytes exceeds --file-max-bytes 6144", out
        )
        self.assertNotIn("alpha.md: 6144", out)

    def test_file_size_flag(self):
        self.add("alpha")
        self.assertIn("--file-max-bytes 50", self.expect(3, "--file-max-bytes", "50"))

    def test_total_size_threshold_at_the_default(self):
        for n in range(12):
            self.add(f"memory-{n:02d}", text=self.sized(f"memory-{n:02d}", 6000))
        out = self.expect(3)
        consolidate = [x for x in out.splitlines() if x.startswith("CONSOLIDATE")]
        self.assertEqual(len(consolidate), 1, out)
        self.assertIn("--store-max-bytes 65536", consolidate[0])

    def test_total_size_flag(self):
        self.add("alpha")
        self.expect(0, "--store-max-bytes", "100000")
        self.assertIn(
            "--store-max-bytes 100", self.expect(3, "--store-max-bytes", "100")
        )

    def test_errors_outrank_a_size_breach(self):
        self.add("alpha")
        self.add("beta", text=memory_text("beta", kind="bogus"))
        out = self.expect(1, "--index-max-lines", "1")
        self.assertIn("ERROR beta.md", out)
        self.assertIn("CONSOLIDATE MEMORY.md", out)
        self.assertIn("status=errors", out)

    def test_archive_does_not_count_toward_active_size(self):
        self.add("alpha")
        self.add("old", archive=True, text=self.sized("old", 50000))
        out = self.expect(0)
        self.assertIn("1 archived", out)
        result = json.loads(self.expect(0, "--json"))
        self.assertLess(result["stats"]["active_bytes"], 2000)


class ArchiveLayout(StoreCase):
    def test_valid_archive_layout(self):
        self.add("alpha")
        self.add("old", archive=True)
        out = self.expect(0)
        self.assertIn("memory store: 1 active, 1 archived", out)

    def test_archive_orphan(self):
        self.add("alpha")
        self.add("old", archive=True, link=False)
        out = self.expect(1)
        self.assertIn("ERROR archive/old.md: orphan, not referenced by ARCHIVE.md", out)

    def test_archive_orphan_when_the_cold_index_is_missing(self):
        self.add("alpha")
        self.add("old", archive=True, link=False)
        self.assertFalse((self.store / "ARCHIVE.md").exists())
        self.assertIn("archive/old.md: orphan", self.expect(1))

    def test_archive_broken_link(self):
        self.add("alpha")
        self.write_index(f"- [Gone](archive/gone.md) {DASH} h\n", name="ARCHIVE.md")
        out = self.expect(1)
        self.assertIn("ERROR ARCHIVE.md:1: broken link: archive/gone.md", out)

    def test_archive_index_without_files_is_clean(self):
        self.add("alpha")
        self.write_index("", name="ARCHIVE.md")
        self.expect(0)

    def test_archive_file_needs_its_own_valid_frontmatter(self):
        self.add("alpha")
        self.add("old", archive=True, text=memory_text("old", kind="bogus"))
        self.assertIn("ERROR archive/old.md", self.expect(1))


class WikiLinks(StoreCase):
    def test_unresolved_wiki_link_is_info_only(self):
        self.add("alpha", text=memory_text(body="See [[ghost]] for more.\n"))
        out = self.expect(0)
        self.assertIn("INFO alpha.md:8: unresolved wiki link [[ghost]]", out)
        self.assertIn("status=ok", out)

    def test_resolved_wiki_links_are_silent(self):
        body = "Related: [[beta]], [[gamma|alias]], [[old-note#section]].\n"
        self.add("alpha", text=memory_text(body=body))
        self.add("beta")
        self.add("gamma", text=memory_text("gamma-name"))
        self.add("old-note", archive=True, text=memory_text("old-note"))
        out = self.expect(0)
        self.assertNotIn("INFO", out)

    def test_wiki_link_resolves_by_name_or_file_stem(self):
        self.add(
            "stem", text=memory_text("other-name", body="[[stem]] [[other-name]]\n")
        )
        self.assertNotIn("INFO", self.expect(0))


class JsonOutput(StoreCase):
    def test_json_shape_for_a_clean_store(self):
        self.add("alpha", text=memory_text(body="[[ghost]]\n"))
        stdout = self.run_checker("--json").stdout
        data = json.loads(stdout)
        self.assertEqual(
            set(data),
            {"status", "exit_code", "errors", "consolidate", "info", "stats"},
        )
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["exit_code"], 0)
        self.assertEqual(data["errors"], [])
        self.assertEqual(data["consolidate"], [])
        self.assertEqual(len(data["info"]), 1)
        self.assertEqual(
            set(data["stats"]), {"active", "archived", "active_bytes", "index_lines"}
        )
        self.assertEqual(data["stats"]["active"], 1)
        self.assertEqual(data["stats"]["archived"], 0)
        self.assertEqual(data["stats"]["index_lines"], 1)
        self.assertGreater(data["stats"]["active_bytes"], 0)

    def test_json_exit_code_matches_the_process(self):
        self.add("alpha")
        consolidate = self.run_checker("--json", "--index-max-lines", "0")
        data = json.loads(consolidate.stdout)
        self.assertEqual((data["status"], data["exit_code"]), ("consolidate", 3))
        self.assertEqual(consolidate.returncode, 3)
        self.assertEqual(len(data["consolidate"]), 1)
        (self.store / "beta.md").write_text(memory_text("beta"), encoding="utf-8")
        errors = self.run_checker("--json")
        data = json.loads(errors.stdout)
        self.assertEqual((data["status"], data["exit_code"]), ("errors", 1))
        self.assertEqual(errors.returncode, 1)
        self.assertTrue(data["errors"])

    def test_json_mode_prints_only_json(self):
        self.add("alpha")
        stdout = self.run_checker("--json").stdout
        self.assertEqual(json.loads(stdout)["status"], "ok")
        self.assertNotIn("memory store:", stdout)


class Usage(StoreCase):
    def test_usage_errors_exit_two(self):
        for args in (
            ("--bogus",),
            ("--index-max-lines", "abc"),
            ("--file-max-bytes", "-1"),
            ("--store",),
        ):
            with self.subTest(args):
                result = self.run_checker(*args, store=False)
                self.assertEqual(result.returncode, 2, result.stderr)

    def test_help_documents_the_exit_codes(self):
        result = self.run_checker("--help", store=False)
        self.assertEqual(result.returncode, 0)
        self.assertIn("3 consolidation needed", result.stdout)


if __name__ == "__main__":
    loader = unittest.defaultTestLoader
    suite = unittest.TestSuite(
        loader.loadTestsFromTestCase(case)
        for case in (
            CleanStores,
            StoreLevelErrors,
            IndexErrors,
            FrontmatterErrors,
            SecretErrors,
            Consolidation,
            ArchiveLayout,
            WikiLinks,
            JsonOutput,
            Usage,
        )
    )
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    failed = len(result.failures) + len(result.errors)
    print(f"{result.testsRun - failed} passed, {failed} failed")
    raise SystemExit(not result.wasSuccessful())
