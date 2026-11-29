#!/usr/bin/env python3
"""Check 90% changed executable-line coverage for one Java source root."""

import argparse
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import xml.etree.ElementTree as ET
from xml.parsers import expat


THRESHOLD = 90
REPORT_LIMIT = 16 * 1024 * 1024
OID = re.compile(rb"(?:[0-9a-f]{40}|[0-9a-f]{64})")
HUNK = re.compile(rb"@@ -[0-9]+(?:,[0-9]+)? \+([0-9]+)(?:,([0-9]+))? @@(?: .*)?")
REGULAR = (b"100644", b"100755")
JAVA_WHITESPACE = re.compile(rb"[ \t\f\r\n]*")
JAVA_IDENTIFIER = re.compile(rb"[A-Za-z_$][A-Za-z0-9_$]*")
GIT_ENV = {
    "PATH": os.defpath, "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_ATTR_NOSYSTEM": "1", "GIT_GRAFT_FILE": os.devnull, "GIT_LITERAL_PATHSPECS": "1",
    "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": "", "GIT_TERMINAL_PROMPT": "0",
}


class InputError(Exception):
    """The available inputs cannot establish a coverage result."""


def need(condition, message):
    if not condition:
        raise InputError(message)


class Git:
    def __init__(self, repo):
        self.repo = repo

    def run(self, *args):
        result = subprocess.run(
            ["git", "--no-pager", "--no-replace-objects", "-c", "advice.graftFileDeprecated=false", *args],
            cwd=self.repo, env=GIT_ENV, capture_output=True, timeout=30, check=False,
        )
        need(result.returncode == 0 and not result.stderr,
             f"git {args[0]} failed or warned (exit {result.returncode}): {result.stderr[:500]!r}")
        return result.stdout

    def commit(self, ref):
        oid = self.run("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").strip()
        need(OID.fullmatch(oid), f"not a commit: {ref!r}")
        return oid

    def merge_base(self, base, head):
        need(self.run("rev-parse", "--is-shallow-repository") == b"false\n", "shallow Git history")
        bases = self.run("merge-base", "--all", base, head).splitlines()
        need(len(bases) == 1 and OID.fullmatch(bases[0]), "expected exactly one merge base")
        return bases[0]

    def has_root(self, commit, root):
        entry = self.run("ls-tree", "-z", "--full-tree", commit, "--", root)
        if not entry:
            return False
        need(re.fullmatch(rb"040000 tree ([0-9a-f]+)\t" + re.escape(root) + rb"\x00", entry),
             f"source root is not a tree: {root!r}")
        return True

    def changes(self, base, head):
        raw = self.run("diff-tree", "-r", "--raw", "-z", "--no-abbrev", "--no-commit-id", "--no-relative",
                       "--ignore-submodules=none", "--no-ext-diff", "--no-textconv", "--find-renames=50%",
                       "-l1000", base, head, "--")
        if not raw:
            return
        fields = raw.split(b"\0")
        need(fields.pop() == b"", "unterminated Git raw record")
        i = 0
        while i < len(fields):
            header = fields[i].split(b" ")
            need(len(header) == 5 and header[0].startswith(b":"), "invalid Git raw record")
            old_mode, new_mode, old_oid, new_oid, status = header
            rename = re.fullmatch(rb"R[0-9]{1,3}", status)
            need(rename or status in (b"A", b"D", b"M", b"T"), f"unsupported Git status: {status!r}")
            end = i + (3 if rename else 2)
            need(end <= len(fields) and all(fields[i + 1:end]) and OID.fullmatch(old_oid)
                 and OID.fullmatch(new_oid), "invalid Git raw paths or object IDs")
            old_path, new_path = fields[i + 1], fields[end - 1]
            yield status, old_mode[1:], new_mode, old_oid, new_oid, old_path, new_path
            i = end

    def source_tree(self, head, root):
        raw = self.run("ls-tree", "-r", "-z", "--full-tree", head, "--", root)
        for entry in raw.split(b"\0")[:-1]:
            metadata, path = entry.split(b"\t", 1)
            mode, _, oid = metadata.split(b" ")
            yield path, mode, oid

    def source(self, oid, path):
        source = self.run("cat-file", "blob", oid)
        need(b"\0" not in source and not re.search(rb"\r(?!\n)", source), f"unsupported Java text: {path!r}")
        source.decode("utf-8")
        return source

    def changed_ranges(self, old_oid, new_oid, length):
        patch = self.run("diff", "--no-ext-diff", "--no-textconv", "--text", "--no-color", "--no-renames",
                         "--diff-algorithm=myers", "--no-indent-heuristic", "--inter-hunk-context=0", "-U0",
                         old_oid, new_oid, "--")
        last = 0
        found = False
        for line in patch.split(b"\n"):
            if line.startswith(b"@@"):
                hunk = HUNK.fullmatch(line)
                need(hunk, "invalid Git hunk header")
                start, count = int(hunk[1]), int(hunk[2] or b"1")
                found = True
                if count:
                    end = start + count - 1
                    need(last < start <= end <= length, "Git hunk outside head source or out of order")
                    yield start, end
                    last = end
                else:
                    need(0 <= start <= length, "Git deletion outside head source")
        need(found, "different Git blobs but no patch hunks")


def valid_path(path):
    return all(part not in ("", ".", "..") and "\0" not in part for part in path.split("/"))


def report_tree(data):
    # JaCoCo's DTD identifier is allowed, but the DTD is never looked up. Internal subsets/entity declarations
    # are rejected before expansion. Build the tree from this parser, not a second, differently configured one.
    parser = expat.ParserCreate(namespace_separator=" ")
    tree = ET.TreeBuilder()

    def doctype(name, system_id, public_id, has_internal_subset):
        need((name, system_id, public_id, has_internal_subset) ==
             ("report", "report.dtd", "-//JACOCO//DTD Report 1.1//EN", 0), "unsupported JaCoCo DOCTYPE")

    parser.StartDoctypeDeclHandler = doctype
    parser.ExternalEntityRefHandler = lambda *_: 0
    parser.StartElementHandler = tree.start
    parser.EndElementHandler = tree.end
    parser.Parse(data, True)
    return tree.close()


def number(element, key):
    value = element.get(key, "")
    need(re.fullmatch(r"[0-9]{1,10}", value), f"invalid JaCoCo {element.tag} {key}: {value[:60]!r}")
    return int(value)


def counters(element, kind):
    nodes = [node for node in element.findall("counter") if node.get("type") == kind]
    need(len(nodes) <= 1, f"duplicate JaCoCo {element.tag} {kind} counter")
    return (number(nodes[0], "missed"), number(nodes[0], "covered")) if nodes else (0, 0)


def read_report(path, sha256):
    need(re.fullmatch(r"[0-9a-f]{64}", sha256), "expected lowercase report SHA-256")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NONBLOCK), "rb") as report:
        need(stat.S_ISREG(os.fstat(report.fileno()).st_mode), "expected a regular report file")
        data = report.read(REPORT_LIMIT + 1)
    need(len(data) <= REPORT_LIMIT, "JaCoCo report exceeds spike size limit")
    need(hashlib.sha256(data).hexdigest() == sha256, "report SHA-256 differs from build evidence")
    root = report_tree(data)
    need(root.tag == "report" and all(e.tag in {"sessioninfo", "package", "counter"} for e in root),
         "expected one flat JaCoCo module report (no aggregate groups)")
    packages = set()
    sources = {}
    for pkg in root.findall("package"):
        name = pkg.get("name")
        need(name is not None and (name == "" or valid_path(name)) and name not in packages,
             f"invalid or duplicate JaCoCo package: {name!r}")
        packages.add(name)
        need(all(e.tag in {"class", "sourcefile", "counter"} for e in pkg), "unexpected JaCoCo package element")
        prefix = name + "/" if name else ""
        for source in pkg.findall("sourcefile"):
            basename = source.get("name", "")
            need(valid_path(basename) and "/" not in basename, f"invalid JaCoCo source name: {basename!r}")
            key = (prefix + basename).encode("utf-8")
            need(key not in sources, f"duplicate JaCoCo source: {key!r}")
            rows = {}
            mi = ci = 0
            for row in source:
                if row.tag == "counter":
                    continue
                need(row.tag == "line" and not len(row), f"unexpected JaCoCo source element: {key!r}")
                nr, missed, covered, mb, cb = (number(row, k) for k in ("nr", "mi", "ci", "mb", "cb"))
                need(nr > 0 and nr not in rows and (missed + covered > 0 or mb + cb == 0),
                     f"invalid or duplicate JaCoCo line: {key!r}:{nr}")
                rows[nr] = (missed, covered)
                mi += missed
                ci += covered
            lines = (sum(m > 0 and c == 0 for m, c in rows.values()), sum(c > 0 for _, c in rows.values()))
            need(counters(source, "LINE") == lines and counters(source, "INSTRUCTION") == (mi, ci),
                 f"JaCoCo source counters do not match line rows: {key!r}")
            sources[key] = rows
        for cls in pkg.findall("class"):
            if sum(counters(cls, "INSTRUCTION")):
                basename = cls.get("sourcefilename", "")
                key = (prefix + basename).encode("utf-8")
                need(basename and "/" not in basename and sources.get(key) and sum(counters(cls, "LINE")),
                     f"no source/line mapping for executable class: {cls.get('name')!r}")
        # JaCoCo package LINE totals can count the same source line in several classes; don't use those totals.
    return sources


def source_package(source, path):
    # A conservative package-header reader, not a Java parser. The successful build is responsible for syntax.
    error = f"cannot verify Java package header: {path!r}"
    need(not re.search(rb"\\u+[0-9a-fA-F]{4}", source), error)

    def skip_trivia(i):
        while True:
            i = JAVA_WHITESPACE.match(source, i).end()
            if source.startswith(b"//", i):
                end = source.find(b"\n", i + 2)
                i = len(source) if end == -1 else end + 1
            elif source.startswith(b"/*", i):
                end = source.find(b"*/", i + 2)
                need(end != -1, error)
                i = end + 2
            else:
                return i

    i = skip_trivia(0)
    token = JAVA_IDENTIFIER.match(source, i)
    if not token or token[0] != b"package":
        need(source[i:i + 1] != b"@", error)  # Could be an annotation preceding a package declaration.
        return b""
    i = token.end()
    parts = []
    while True:
        token = JAVA_IDENTIFIER.match(source, skip_trivia(i))
        need(token, error)
        parts.append(token[0])
        i = skip_trivia(token.end())
        if source[i:i + 1] == b";":
            return b"/".join(parts)
        need(source[i:i + 1] == b".", error)
        i += 1


def measure(git, merge_base, head, root, sources):
    at_base, at_head = (git.has_root(commit, root) for commit in (merge_base, head))
    need(at_base or at_head, f"source root missing from both trees: {root!r}")
    prefix = root + b"/"

    def in_scope(path):
        return path.startswith(prefix) and path.endswith(b".java")

    peers = None
    checked = set()
    covered = executable = nonexecutable = 0
    for status, old_mode, new_mode, old_oid, new_oid, old_path, path in git.changes(merge_base, head):
        if status == b"D" or not path.startswith(prefix):
            continue
        need(new_mode not in (b"120000", b"160000"), f"symlink or submodule under source root: {path!r}")
        if not in_scope(path):
            continue
        need(new_mode in REGULAR, f"not a regular Java source: {path!r}")
        prior_source = in_scope(old_path) and old_mode in REGULAR
        if prior_source and old_oid == new_oid:
            continue
        source = git.source(new_oid, path)
        length = source.count(b"\n") + bool(source and not source.endswith(b"\n"))
        ranges = (list(git.changed_ranges(old_oid, new_oid, length)) if prior_source else
                  [(1, length)] if length else [])
        if not ranges:
            continue
        key = path[len(prefix):]
        if key == b"module-info.java":
            # A successfully compiled root JPMS descriptor has no executable bytecode/JaCoCo source entry.
            # Keep every changed line as non-executable; accepted N/A needs the trusted CI evidence checks.
            need(not any(mi + ci for mi, ci in sources.get(key, {}).values()),
                 f"executable JaCoCo rows for module descriptor: {path!r}")
            count = sum(end - start + 1 for start, end in ranges)
            nonexecutable += count
            print(f"{path!r}: {count} proven non-executable JPMS descriptor lines")
            continue
        need(key in sources, f"no matching JaCoCo source for {path!r}")
        basename = key.rsplit(b"/", 1)[-1]
        if peers is None:
            peers = {}
            for peer, mode, oid in git.source_tree(head, root):
                if in_scope(peer):
                    peers.setdefault(peer.rsplit(b"/", 1)[-1], []).append((peer, mode, oid))
        if basename not in checked:
            # JaCoCo groups bytecode by package + SourceFile, not Git path. Check all same-name peers
            # even if unchanged; a second off-layout file can otherwise share the changed file's XML record.
            same_name = peers.get(basename, ())
            need(any(peer == path and oid == new_oid for peer, _, oid in same_name),
                 f"changed source missing from head tree: {path!r}")
            for peer, mode, oid in same_name:
                need(mode in REGULAR, f"not a regular Java source: {peer!r}")
                expected_package = peer[len(prefix):].rpartition(b"/")[0]
                declared = source_package(source if peer == path else git.source(oid, peer), peer)
                need(declared == expected_package, f"Java package/path mismatch; ambiguous source mapping: {peer!r}")
            checked.add(basename)
        rows = sources[key]
        need(max(rows, default=0) <= length, f"JaCoCo line outside head source: {path!r}")
        # Sweep sorted report rows and disjoint ranges without materializing all changed line numbers.
        candidates = sum(end - start + 1 for start, end in ranges)
        hit = total = i = 0
        for nr, (mi, ci) in sorted(rows.items()):
            while i < len(ranges) and nr > ranges[i][1]:
                i += 1
            if i == len(ranges):
                break
            if ranges[i][0] <= nr and mi + ci > 0:
                total += 1
                hit += ci > 0
        covered += hit
        executable += total
        nonexecutable += candidates - total
        print(f"{path!r}: {hit}/{total} executable lines covered; {candidates - total} non-executable")
    return covered, executable, nonexecutable


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--base", required=True, help="target commit/ref available locally")
    parser.add_argument("--head", required=True, help="revision under test")
    parser.add_argument("--source-root", required=True, help="repository-relative Maven Java source root")
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--report-head", required=True, help="full commit OID recorded by the trusted build")
    parser.add_argument("--report-sha256", required=True, help="SHA-256 recorded by the trusted build")
    args = parser.parse_args(argv)
    try:
        need(valid_path(args.source_root), "expected a canonical repository-relative source root")
        git = Git(args.repo)
        base, head = git.commit(args.base), git.commit(args.head)
        need(args.report_head == head.decode("ascii"), "report head differs from the evaluated head")
        merge_base = git.merge_base(base, head)
        sources = read_report(args.report, args.report_sha256)
        print(f"base={base.decode()} head={head.decode()} merge-base={merge_base.decode()}")
        covered, executable, nonexecutable = measure(git, merge_base, head, args.source_root.encode(), sources)
        prefix = args.source_root.encode() + b"/"
        removed_scope = False
        for status, _, _, old_oid, new_oid, old_path, new_path in git.changes(merge_base, head):
            if not old_path.startswith(prefix) or not old_path.endswith(b".java"):
                continue
            if status == b"D" or not new_path.startswith(prefix) or not new_path.endswith(b".java"):
                removed_scope = True
            elif status != b"A" and old_oid != new_oid:
                patch = git.run("diff", "--no-ext-diff", "--no-textconv", "--text", "--no-color", "-U0",
                                old_oid, new_oid, "--")
                removed_scope |= bool(re.search(rb"^@@ -[0-9]+(?:,[0-9]+)? \+[0-9]+,0 @@", patch, re.M))
    except (InputError, OSError, ValueError, expat.ExpatError, subprocess.SubprocessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if removed_scope:
        print("FAIL: deleted Java scope or pure line removals cannot be classified as non-executable")
        return 1
    if not executable:
        print(f"N/A: no changed executable Java lines ({nonexecutable} proven non-executable)")
        return 0
    passed = 100 * covered >= THRESHOLD * executable
    whole, fraction = divmod(10000 * covered // executable, 100)
    print(f"{'PASS' if passed else 'FAIL'}: {covered}/{executable} changed executable lines covered "
          f"({whole}.{fraction:02d}%; required >= {THRESHOLD}%; {nonexecutable} non-executable)")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
