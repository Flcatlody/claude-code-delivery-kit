#!/usr/bin/env python3
"""Check the Claude Code memory store of a project for integrity and size.

Run at each goal's close (and optionally on a schedule). The store is read-only
input: this tool never writes, moves or deletes anything. Default store:
~/.claude/projects/<slug>/memory, where <slug> is the project root with every
character outside [A-Za-z0-9] replaced by "-", which is how Claude Code names a
project directory. The project root is the main checkout of the enclosing Git
repository (the parent of `git rev-parse --git-common-dir`), so the same store is
found from the repository root, from any subdirectory and from a linked worktree.
Outside a Git repository the current working directory is the project root. Pass
--store PATH when your installation names the store differently or when you check
another project.

Store layout: MEMORY.md is the active index (one `- [Title](file.md) - hook`
line per memory), the top-level *.md files are the active memories, the optional
ARCHIVE.md is the cold index and archive/ holds the archived memories. Index
link targets resolve relative to the store directory.

Exit codes:
  0  clean (an empty store is clean)
  1  errors in a store that exists: missing/malformed index line, broken link,
     orphan, bad frontmatter, duplicate name or secret-like content
  2  usage error: a bad flag, or a store path that does not exist or is not a
     directory (for example a project that has no memory store yet)
  3  consolidation needed: an index or file size threshold is breached; only
     reported when there are no errors

Unresolved [[name]] wiki links are informational and never change the exit code.
Secret findings name the file, line and pattern only, never the matched value.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path


def project_root() -> str:
    """The main checkout of the enclosing Git repository, else the working directory."""
    cwd = os.getcwd()
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--git-common-dir"],
            capture_output=True,
            text=True,
            cwd=cwd,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return cwd
    common = out.stdout.strip()
    if out.returncode != 0 or not common:
        return cwd
    common = os.path.normpath(os.path.join(cwd, common))
    # A normal or linked-worktree checkout keeps its repository in <root>/.git.
    # Anything else (a bare repository, a submodule's modules directory) has no
    # main checkout to name, so the working directory stays the project root.
    if os.path.basename(common) == ".git":
        return os.path.dirname(common)
    return cwd


def default_store() -> str:
    """The memory directory Claude Code uses for the current project."""
    slug = re.sub(r"[^A-Za-z0-9]", "-", project_root())
    return f"~/.claude/projects/{slug}/memory"


INDEX_NAME = "MEMORY.md"
ARCHIVE_INDEX_NAME = "ARCHIVE.md"
ARCHIVE_DIR = "archive"
TYPES = ("user", "feedback", "project", "reference")
SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
INDEX_FORMAT = "- [Title](file.md) — hook"
INDEX_LINE = re.compile(
    r"^- \[(?P<title>[^\]]+)\]\((?P<target>[^)\s]+)\)"
    r"(?:(?:\s*—\s*|\s+-\s+)(?P<hook>\S.*))?\s*$"
)
FRONTMATTER_KEY = re.compile(
    r"^(?P<indent>[ \t]*)(?P<key>[A-Za-z_][A-Za-z0-9_.-]*)[ \t]*:"
    r"(?:[ \t]+(?P<value>.*))?$"
)
BLOCK_SCALAR = re.compile(r"^[|>][+-]?[0-9]?$")
WIKI_LINK = re.compile(r"\[\[([^\[\]|#\n]+)(?:[|#][^\[\]\n]*)?\]\]")
# Pattern names are what findings report. The matched text never leaves a scan.
SECRET_PATTERNS = (
    ("private-key-header", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("github-token", re.compile(r"ghp_[A-Za-z0-9]{20,}")),
    ("api-key-sk", re.compile(r"sk-[A-Za-z0-9_-]{20,}")),
    ("aws-access-key-id", re.compile(r"AKIA[0-9A-Z]{16}")),
    (
        "credential-assignment",
        re.compile(r"\b(password|passwd|secret|token)\s*[:=]\s*\S{6,}", re.IGNORECASE),
    ),
)
STATUS_EXIT = {"ok": 0, "errors": 1, "consolidate": 3}


@dataclass
class Limits:
    index_max_lines: int = 150
    index_max_bytes: int = 12288
    file_max_bytes: int = 6144
    store_max_bytes: int = 65536


@dataclass
class Scalar:
    value: str
    line: int
    quoted: bool = False
    commented: bool = False
    problem: str = ""


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    consolidate: list[str] = field(default_factory=list)
    info: list[str] = field(default_factory=list)
    active: int = 0
    archived: int = 0
    active_bytes: int = 0
    index_lines: int = 0

    @property
    def status(self) -> str:
        if self.errors:
            return "errors"
        return "consolidate" if self.consolidate else "ok"


def split_lines(text: str) -> list[str]:
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return lines


def parse_scalar(raw: str, line: int) -> Scalar:
    raw = raw.strip()
    if not raw or raw.startswith("#"):
        return Scalar("", line)
    if raw[0] in "\"'":
        quote, out, i = raw[0], [], 1
        while i < len(raw):
            char = raw[i]
            if quote == '"' and char == "\\" and i + 1 < len(raw):
                out.append({"n": "\n", "t": "\t"}.get(raw[i + 1], raw[i + 1]))
                i += 2
            elif quote == "'" and raw[i : i + 2] == "''":
                out.append("'")
                i += 2
            elif char == quote:
                rest = raw[i + 1 :]
                if rest.strip() and not (
                    rest[0] in " \t" and rest.lstrip().startswith("#")
                ):
                    return Scalar("".join(out), line, True, False, "text after quote")
                return Scalar("".join(out), line, True)
            else:
                out.append(char)
                i += 1
        return Scalar("".join(out), line, True, False, "unterminated quote")
    comment = re.search(r"[ \t]#", raw)
    value = raw[: comment.start()].rstrip() if comment else raw
    return Scalar(value, line, False, comment is not None)


def parse_frontmatter(lines: list[str]) -> tuple[dict[str, Scalar] | None, str]:
    """Parse the leading frontmatter block of a memory file.

    Only the YAML subset memory files use is understood: top-level `key: value`
    pairs and one nested mapping (`metadata:`), with plain, quoted and block
    scalars. Nested keys are stored as `parent.child`. Returns (fields, "") or
    (None, problem) when the block is missing or unterminated.
    """
    if not lines or lines[0].lstrip("\ufeff").rstrip() != "---":
        return None, "frontmatter missing (the file must start with ---)"
    end = next(
        (n for n in range(1, len(lines)) if lines[n].rstrip() in ("---", "...")),
        None,
    )
    if end is None:
        return None, "frontmatter unterminated (no closing ---)"
    fields: dict[str, Scalar] = {}
    parent = ""
    n = 1
    while n < end:
        match = FRONTMATTER_KEY.match(lines[n])
        n += 1
        if not match:
            continue
        indent = len(match["indent"].expandtabs(2))
        key, raw, lineno = match["key"], match["value"] or "", n
        scalar = parse_scalar(raw, lineno)
        if indent == 0:
            parent = key if not scalar.value and not scalar.quoted else ""
        elif not parent:
            continue
        full = key if indent == 0 else f"{parent}.{key}"
        if BLOCK_SCALAR.match(raw.strip()):
            body: list[str] = []
            while n < end and (not lines[n].strip() or lines[n][:1] in " \t"):
                body.append(lines[n].strip())
                n += 1
            joined = ("\n" if raw.startswith("|") else " ").join(body).strip()
            fields[full] = Scalar(joined, lineno, True)
        else:
            fields[full] = scalar
    return fields, ""


def scan_secrets(rel: str, lines: list[str], report: Report) -> None:
    for number, text in enumerate(lines, 1):
        for name, pattern in SECRET_PATTERNS:
            if pattern.search(text):
                report.errors.append(f"{rel}:{number}: secret-like content ({name})")


class Checker:
    def __init__(self, store: Path, limits: Limits):
        self.store = store
        self.limits = limits
        self.report = Report()
        self.texts: dict[Path, list[str] | None] = {}

    def rel(self, path: Path) -> str:
        return path.relative_to(self.store).as_posix()

    def error(self, message: str) -> None:
        self.report.errors.append(message)

    def read(self, path: Path) -> list[str] | None:
        if path not in self.texts:
            try:
                data = path.read_bytes()
            except OSError as exc:
                self.error(f"{self.rel(path)}: cannot read ({exc.strerror})")
                self.texts[path] = None
            else:
                text = data.decode("utf-8", errors="replace")
                self.texts[path] = split_lines(text)
        return self.texts[path]

    def size(self, path: Path) -> int:
        try:
            return path.stat().st_size
        except OSError:
            return 0

    def run(self) -> Report:
        store = self.store
        if not store.exists():
            self.error(f"{store}: store directory not found")
            return self.report
        if not store.is_dir():
            self.error(f"{store}: store is not a directory")
            return self.report
        index = store / INDEX_NAME
        archive_index = store / ARCHIVE_INDEX_NAME
        actives = sorted(
            p
            for p in store.glob("*.md")
            if p.is_file() and p.name not in (INDEX_NAME, ARCHIVE_INDEX_NAME)
        )
        archive_dir = store / ARCHIVE_DIR
        archived = (
            sorted(p for p in archive_dir.rglob("*.md") if p.is_file())
            if archive_dir.is_dir()
            else []
        )
        self.report.active = len(actives)
        self.report.archived = len(archived)

        active_refs: set[str] = set()
        if index.is_file():
            active_refs = self.check_index(index)
        elif actives:
            self.error(
                f"{INDEX_NAME}: missing while {len(actives)} active memory "
                "file(s) exist"
            )
        archive_refs = (
            self.check_index(archive_index) if archive_index.is_file() else set()
        )

        if index.is_file():
            for path in actives:
                if str(path) not in active_refs:
                    self.error(
                        f"{self.rel(path)}: orphan, not referenced by {INDEX_NAME}"
                    )
        for path in archived:
            if str(path) not in archive_refs:
                self.error(
                    f"{self.rel(path)}: orphan, not referenced by {ARCHIVE_INDEX_NAME}"
                )

        names: dict[str, str] = {}
        for path in [*actives, *archived]:
            self.check_memory(path, names)
        self.check_secrets(
            [p for p in (index, archive_index) if p.is_file()] + actives + archived
        )
        self.check_sizes(index, actives)
        self.check_wiki_links([*actives, *archived], names)
        return self.report

    def check_index(self, path: Path) -> set[str]:
        lines = self.read(path)
        refs: set[str] = set()
        if lines is None:
            return refs
        label = self.rel(path)
        if path.name == INDEX_NAME:
            self.report.index_lines = len(lines)
        for number, text in enumerate(lines, 1):
            if not text.strip():
                continue
            match = INDEX_LINE.match(text)
            if not match:
                self.error(
                    f"{label}:{number}: not an index line (expected {INDEX_FORMAT})"
                )
                continue
            target = match["target"]
            resolved = Path(os.path.normpath(self.store / target))
            if resolved != self.store and self.store not in resolved.parents:
                self.error(f"{label}:{number}: link target outside the store: {target}")
            elif not resolved.is_file():
                self.error(f"{label}:{number}: broken link: {target}")
            else:
                refs.add(str(resolved))
        return refs

    def check_memory(self, path: Path, names: dict[str, str]) -> None:
        lines = self.read(path)
        if lines is None:
            return
        label = self.rel(path)
        fields, problem = parse_frontmatter(lines)
        if fields is None:
            self.error(f"{label}:1: {problem}")
            return
        name = fields.get("name")
        if name is None or not name.value:
            self.error(f"{label}:{name.line if name else 1}: name missing")
        elif name.problem or not SLUG.match(name.value):
            self.error(f"{label}:{name.line}: name must match {SLUG.pattern}")
        else:
            if name.value in names:
                self.error(
                    f"{label}:{name.line}: duplicate name {name.value} "
                    f"(also in {names[name.value]})"
                )
            names.setdefault(name.value, label)
        desc = fields.get("description")
        if desc is None or not desc.value:
            self.error(
                f"{label}:{desc.line if desc else 1}: description missing or empty"
            )
        elif desc.problem:
            self.error(
                f"{label}:{desc.line}: description is malformed ({desc.problem})"
            )
        elif desc.commented:
            self.error(
                f"{label}:{desc.line}: description is unquoted and contains ' #' "
                "(YAML would truncate it); quote the value"
            )
        kind = next(
            (
                f
                for f in (fields.get("metadata.type"), fields.get("type"))
                if f and f.value
            ),
            None,
        )
        if kind is None:
            self.error(f"{label}:1: type missing (metadata.type or type)")
        elif kind.problem or kind.value not in TYPES:
            self.error(f"{label}:{kind.line}: type must be one of {', '.join(TYPES)}")

    def check_secrets(self, paths: list[Path]) -> None:
        for path in paths:
            lines = self.read(path)
            if lines is not None:
                scan_secrets(self.rel(path), lines, self.report)

    def check_sizes(self, index: Path, actives: list[Path]) -> None:
        limits, report = self.limits, self.report
        total = 0
        if index.is_file():
            index_bytes = self.size(index)
            total += index_bytes
            if report.index_lines > limits.index_max_lines:
                report.consolidate.append(
                    f"{INDEX_NAME}: {report.index_lines} lines exceeds "
                    f"--index-max-lines {limits.index_max_lines}"
                )
            if index_bytes > limits.index_max_bytes:
                report.consolidate.append(
                    f"{INDEX_NAME}: {index_bytes} bytes exceeds "
                    f"--index-max-bytes {limits.index_max_bytes}"
                )
        for path in actives:
            size = self.size(path)
            total += size
            if size > limits.file_max_bytes:
                report.consolidate.append(
                    f"{self.rel(path)}: {size} bytes exceeds "
                    f"--file-max-bytes {limits.file_max_bytes}"
                )
        report.active_bytes = total
        if total > limits.store_max_bytes:
            report.consolidate.append(
                f"store: {total} active bytes exceeds "
                f"--store-max-bytes {limits.store_max_bytes}"
            )

    def check_wiki_links(self, paths: list[Path], names: dict[str, str]) -> None:
        known = set(names) | {p.stem for p in paths}
        for path in paths:
            for number, text in enumerate(self.texts.get(path) or [], 1):
                for match in WIKI_LINK.finditer(text):
                    target = match.group(1).strip()
                    if target not in known:
                        self.report.info.append(
                            f"{self.rel(path)}:{number}: unresolved wiki link "
                            f"[[{target[:80]}]]"
                        )


def check_store(store: Path, limits: Limits) -> Report:
    return Checker(store, limits).run()


def non_negative(text: str) -> int:
    try:
        value = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not an integer: {text!r}") from None
    if value < 0:
        raise argparse.ArgumentTypeError("must not be negative")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Check a Claude Code memory store (read-only).",
        epilog=(
            "Exit codes: 0 clean, 1 errors in the store, 2 usage or no such store "
            "directory, 3 consolidation needed."
        ),
    )
    fallback = default_store()
    parser.add_argument(
        "--store",
        default=fallback,
        help=f"store directory (default for this project: {fallback})",
    )
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    defaults = Limits()
    for flag, attr, what in (
        ("--index-max-lines", "index_max_lines", "MEMORY.md line count"),
        ("--index-max-bytes", "index_max_bytes", "MEMORY.md size in bytes"),
        ("--file-max-bytes", "file_max_bytes", "size of one active memory file"),
        ("--store-max-bytes", "store_max_bytes", "total active bytes (no archive)"),
    ):
        parser.add_argument(
            flag,
            type=non_negative,
            default=getattr(defaults, attr),
            metavar="N",
            help=f"consolidate above this {what} (default %(default)s)",
        )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    store = Path(os.path.abspath(os.path.expanduser(args.store)))
    if not store.is_dir():
        reason = "store is not a directory" if store.exists() else "no such store directory"
        message = f"{store}: {reason} (pass --store PATH, or save a memory first)"
        if args.json:
            print(
                json.dumps(
                    {"status": "usage", "exit_code": 2, "errors": [message]},
                    indent=2,
                )
            )
        else:
            print(f"memory store: {message}", file=sys.stderr)
        return 2
    limits = Limits(
        args.index_max_lines,
        args.index_max_bytes,
        args.file_max_bytes,
        args.store_max_bytes,
    )
    report = check_store(store, limits)
    status = report.status
    code = STATUS_EXIT[status]
    if args.json:
        payload = {
            "status": status,
            "exit_code": code,
            "errors": report.errors,
            "consolidate": report.consolidate,
            "info": report.info,
            "stats": {
                "active": report.active,
                "archived": report.archived,
                "active_bytes": report.active_bytes,
                "index_lines": report.index_lines,
            },
        }
        print(json.dumps(payload, indent=2))
        return code
    for label, items in (
        ("ERROR", report.errors),
        ("CONSOLIDATE", report.consolidate),
        ("INFO", report.info),
    ):
        for item in items:
            print(f"{label} {item}")
    print(
        f"memory store: {report.active} active, {report.archived} archived, "
        f"{report.active_bytes} bytes active; status={status}"
    )
    return code


if __name__ == "__main__":
    sys.exit(main())
