"""Edge tests against disposable Git object stores (no branch commits)."""

import contextlib
import hashlib
import io
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from changed_coverage import Git, main


ROOT = "src/main/java"
SOURCE = ROOT + "/p/C.java"
DTD = b'<!DOCTYPE report PUBLIC "-//JACOCO//DTD Report 1.1//EN" "report.dtd">'


class Repo:
    def __init__(self, path):
        self.path = path
        self.git = Git(path)
        self.git.run("init", "-q", "--template=")
        self.git.run("config", "user.name", "Coverage experiment")
        self.git.run("config", "user.email", "coverage@example.invalid")
        self.git.run("config", "core.autocrlf", "false")

    def write(self, relative, text):
        path = self.path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode() if isinstance(text, str) else text)

    def snapshot(self, name, *parents):
        self.git.run("add", "-A")
        tree = self.git.run("write-tree").strip()
        return self.git.run("commit-tree", tree, *(p for parent in parents for p in ("-p", parent)),
                            "-m", name).decode().strip()


def report(*entries):
    root = ET.Element("report", name="edge-test")
    packages = {}
    for package, name, lines in entries:
        if package not in packages:
            packages[package] = ET.SubElement(root, "package", name=package)
        src = ET.SubElement(packages[package], "sourcefile", name=name)
        for nr, mi, ci in lines:
            ET.SubElement(src, "line", nr=str(nr), mi=str(mi), ci=str(ci), mb="0", cb="0")
        for kind, missed, covered in (
            ("LINE", sum(mi > 0 and ci == 0 for _, mi, ci in lines), sum(ci > 0 for _, _, ci in lines)),
            ("INSTRUCTION", sum(mi for _, mi, _ in lines), sum(ci for _, _, ci in lines)),
        ):
            ET.SubElement(src, "counter", type=kind, missed=str(missed), covered=str(covered))
    return DTD + ET.tostring(root)


class CoverageTests(unittest.TestCase):
    def setUp(self):
        scratch = self.enterContext(tempfile.TemporaryDirectory())
        self.repo = Repo(Path(scratch))
        self.repo.write(SOURCE, "package p;\nclass C {\n int f() { return 1; }\n}\n")
        self.base = self.repo.snapshot("base")

    def check(self, head, xml, code, marker, *, base=None, report_head=None, root=ROOT, sha=None):
        path = self.repo.path / ".git" / "input.xml"
        path.unlink(missing_ok=True)
        if xml is not None:
            path.write_bytes(xml)
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            status = main(["--repo", str(self.repo.path), "--base", base or self.base, "--head", head,
                           "--source-root", root, "--report", str(path), "--report-head", report_head or head,
                           "--report-sha256", sha or hashlib.sha256(xml or b"").hexdigest()])
        output = stdout.getvalue() + stderr.getvalue()
        self.assertEqual(status, code, output)
        self.assertIn(marker, output)
        return output

    def changed(self, base=None):
        self.repo.write(SOURCE, "package p;\nclass C {\n int f() { return 2; }\n}\n")
        return self.repo.snapshot("head", base or self.base)

    def test_at_threshold_partial_line_and_no_final_newline(self):
        self.repo.write(ROOT + "/Default.java", "\n".join(f"int v{i} = 0;" for i in range(10)))
        head = self.repo.snapshot("addition", self.base)
        lines = [(i, 1, int(i < 10)) for i in range(1, 11)]
        self.check(head, report(("", "Default.java", lines)), 0, "PASS: 9/10")
        lines[0] = (1, 1, 0)
        self.check(head, report(("", "Default.java", lines)), 1, "FAIL: 8/10")

    def test_rounding_cannot_turn_shortfall_into_pass(self):
        self.repo.write(ROOT + "/Default.java", "class Default {\n" + " int n;\n" * 9999 + "}\n")
        head = self.repo.snapshot("large addition", self.base)
        lines = [(i + 2, 1, int(i < 8999)) for i in range(9999)]
        result = self.check(head, report(("", "Default.java", lines)), 1, "FAIL: 8999/9999")
        self.assertIn("89.99%", result)

    def test_modified_disjoint_hunks_and_nonexecutable(self):
        self.repo.write(SOURCE, "package p;\n// changed comment\nclass C {\n int f() { return 2; }\n}\n// eof\n")
        head = self.repo.snapshot("two hunks", self.base)
        self.check(head, report(("p", "C.java", [(3, 2, 0), (4, 0, 1)])), 0,
                   "1/1 executable lines covered; 2 non-executable")

    def test_comment_only(self):
        with (self.repo.path / SOURCE).open("a") as stream:
            stream.write("// note\n")
        head = self.repo.snapshot("comment", self.base)
        self.check(head, report(("p", "C.java", [(3, 5, 0)])), 0, "N/A: no changed executable Java lines (1")

    def test_pure_line_removal_fails_not_na(self):
        self.repo.write(SOURCE, "package p;\nclass C {\n}\n")
        head = self.repo.snapshot("remove method", self.base)
        self.check(head, report(), 1, "FAIL: deleted Java scope or pure line removals")

    def test_deleted_source_fails_not_na(self):
        (self.repo.path / SOURCE).unlink()
        self.check(self.repo.snapshot("delete", self.base), report(), 1, "FAIL: deleted Java scope")

    def test_unchanged_rename_within_java_scope_is_nonexecutable_na(self):
        (self.repo.path / SOURCE).rename(self.repo.path / ROOT / "p/C\t with\nspace.java")
        self.check(self.repo.snapshot("rename", self.base), report(), 0, "N/A: no changed executable Java lines")

    def test_edited_rename_only_counts_edit(self):
        previous = "package p;\nclass C {\n" + "    // unchanged long explanatory comment\n" * 8
        self.repo.write(SOURCE, previous + "    int f() { return 0; }\n}\n")
        base = self.repo.snapshot("longer base", self.base)
        (self.repo.path / SOURCE).unlink()
        self.repo.write(ROOT + "/p/D.java", previous + "    int f() { return 1; }\n}\n")
        head = self.repo.snapshot("edited rename", base)
        self.check(head, report(("p", "D.java", [(3, 1, 0), (11, 0, 1)])), 0, "PASS: 1/1", base=base)

    def test_move_into_scope_counts_all_lines(self):
        code = "package p;\nclass A {}\n"
        self.repo.write("elsewhere/p/A.java", code)
        base = self.repo.snapshot("out of scope", self.base)
        (self.repo.path / "elsewhere/p/A.java").rename(self.repo.path / ROOT / "p/A.java")
        head = self.repo.snapshot("move into scope", base)
        self.check(head, report(("p", "A.java", [(2, 1, 0)])), 1, "FAIL: 0/1", base=base)

    def test_literal_path_root_and_attributes_do_not_hide_patch(self):
        self.repo.write(".gitattributes", "*.java -diff\n")
        self.repo.write("[root]/p/C.java", "package p;\r\nclass C {}\r\n")
        base = self.repo.snapshot("literal root", self.base)
        self.repo.git.run("config", "diff.external", "false")
        self.repo.write("[root]/p/C.java", "package p;\r\nclass C { int x = 1; }\r\n")
        head = self.repo.snapshot("edit literal root", base)
        self.check(head, report(("p", "C.java", [(2, 1, 0)])), 1, "FAIL: 0/1", root="[root]", base=base)

    def test_out_of_scope_tests_and_mode_only(self):
        self.repo.write("src/test/java/p/C.java", "class C {}\n")
        (self.repo.path / SOURCE).chmod(0o755)
        self.check(self.repo.snapshot("mode and test edit", self.base), report(), 0, "N/A")

    def test_ambiguous_or_missing_source(self):
        head = self.changed()
        row = [(3, 0, 1)]
        self.check(head, report(("other", "C.java", row)), 2, "no matching JaCoCo source")
        self.check(head, report(("p", "C.java", row), ("p", "C.java", row)), 2, "duplicate JaCoCo source")
        self.check(head, report(("p", "C.java", row), ("other", "C.java", row)), 0, "PASS: 1/1")
        self.check(head, report(("p", "C.java", [(33, 0, 1)])), 2, "line outside head source")
        self.check(head, report(("p", "C.java", row + row)), 2, "duplicate JaCoCo line")
        self.check(head, report(("p", "C.java", row)).replace(b'ci="1"', b'ci="0"'), 2, "counters do not match")
        self.check(head, report(), 2, "source root missing", root="missing")

    def test_same_basename_in_canonical_packages_but_not_off_layout(self):
        self.repo.write(ROOT + "/other/C.java", "/* package p; */\npackage /* ok */ other;\nclass Peer {}\n")
        base = self.repo.snapshot("canonical peers", self.base)
        head = self.changed(base)
        xml = report(("p", "C.java", [(3, 0, 1)]), ("other", "C.java", [(3, 1, 0)]))
        self.check(head, xml, 0, "PASS: 1/1", base=base)
        self.repo.write(ROOT + "/other/C.java", "package p;\nclass Peer {}\n")
        bad_base = self.repo.snapshot("off-layout peer", self.base)
        with (self.repo.path / SOURCE).open("a") as stream:
            stream.write("// edited\n")
        head = self.repo.snapshot("edit with an unchanged ambiguous peer", bad_base)
        self.check(head, xml, 2, "Java package/path mismatch", base=bad_base)

    def test_symlink_and_binary_sources(self):
        (self.repo.path / SOURCE).unlink()
        (self.repo.path / SOURCE).symlink_to("Other.java")
        self.check(self.repo.snapshot("link", self.base), report(), 2, "symlink or submodule")
        (self.repo.path / SOURCE).unlink()
        self.repo.write(SOURCE, b"class C {}\x00\n")
        self.check(self.repo.snapshot("binary", self.base), report(), 2, "unsupported Java text")

    def test_report_missing_wrong_provenance_or_malformed(self):
        head = self.changed()
        xml = report(("p", "C.java", [(3, 0, 1)]))
        self.check(head, None, 2, "No such file")
        self.check(head, xml, 2, "report head differs", report_head=self.base)
        self.check(head, xml, 2, "SHA-256 differs", sha="0" * 64)
        self.check(head, b"<report>", 2, "no element found")
        self.check(head, b"<report><group name='g'/></report>", 2, "no aggregate groups")
        self.check(head, b'<!DOCTYPE report [<!ENTITY x SYSTEM "file:///unread">]><report/>',
                   2, "unsupported JaCoCo DOCTYPE")
        self.check(head, b'<!DOCTYPE report SYSTEM "https://example.invalid/report.dtd"><report/>',
                   2, "unsupported JaCoCo DOCTYPE")
        self.check(head, b'<report><package name="p"><class name="C"><counter '
                   b'type="INSTRUCTION" missed="0" covered="1"/></class></package></report>',
                   2, "no source/line mapping")

    def test_merge_base_ignores_target_only_edits_and_dirty_worktree(self):
        self.repo.write(ROOT + "/p/OnlyTarget.java", "package p;\nclass OnlyTarget {}\n")
        target = self.repo.snapshot("target branch", self.base)
        (self.repo.path / ROOT / "p/OnlyTarget.java").unlink()
        head = self.changed()
        self.repo.write(SOURCE, "dirty worktree is not compared\n")
        result = self.check(head, report(("p", "C.java", [(3, 0, 1)])), 0, "PASS: 1/1", base=target)
        self.assertIn("merge-base=" + self.base, result)

    def test_shallow_unrelated_and_multiple_merge_bases(self):
        head = self.changed()
        remote = self.repo.snapshot("independent history")
        self.check(head, report(), 2, "git merge-base failed", base=remote)
        other = self.repo.snapshot("second branch", self.base)
        left = self.repo.snapshot("merge left", head, other)
        right = self.repo.snapshot("merge right", other, head)
        self.check(left, report(), 2, "expected exactly one merge base", base=right)
        self.repo.write(".git/shallow", head + "\n")
        self.check(head, report(), 2, "shallow Git history")


if __name__ == "__main__":
    unittest.main()
