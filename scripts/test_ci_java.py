import contextlib
import io
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from zipfile import ZipFile

import ci_java as gate

START = 1_795_940_000_000_000_000
END = START + 2_000_000_000
SUITE = b'<testsuite tests="1" errors="0" failures="0" skipped="0"><testcase/></testsuite>'


class ReactorTest(unittest.TestCase):
    def pom(self, project, module, body):
        path = project / module / 'pom.xml'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f'<project xmlns="{gate.MAVEN_NS["m"]}">{body}</project>', encoding='utf-8')

    def test_literal_nested_modules_match_policy(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            self.pom(project, '.', '<packaging>pom</packaging><modules><module>group</module></modules>')
            self.pom(project, 'group', '<packaging>pom</packaging><modules><module>java</module></modules>')
            self.pom(project, 'group/java', '<profiles><profile><id>pit</id></profile></profiles>')
            gate.reactor(project, {'.': 'pom', 'group': 'pom', 'group/java': ['surefire']})
            with self.assertRaisesRegex(ValueError, 'undeclared or repeated reactor module: group/java'):
                gate.reactor(project, {'.': 'pom', 'group': 'pom'})

    def test_profile_modules_rejected_in_root_and_nested_poms_regardless_of_activation(self):
        for module in ('.', 'group'):
            for activation in ('', '<activation><activeByDefault>true</activeByDefault></activation>'):
                with self.subTest(module=module, activation=activation), tempfile.TemporaryDirectory() as directory:
                    project = Path(directory)
                    profile = (f'<profiles><profile><id>extra</id>{activation}'
                               '<modules><module>extra</module></modules></profile></profiles>')
                    for name in ('.', 'group'):
                        children = '<modules><module>group</module></modules>' if name == '.' else ''
                        self.pom(project, name, '<packaging>pom</packaging>' + children + (profile if name == module else ''))
                    with self.assertRaisesRegex(ValueError, 'profile-declared modules are unsupported'):
                        gate.reactor(project, {'.': 'pom', 'group': 'pom'})

    def test_maven_subprojects_syntax_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            self.pom(project, '.', '<packaging>pom</packaging><subprojects><subproject>a</subproject></subprojects>')
            with self.assertRaisesRegex(ValueError, 'subprojects syntax is unsupported'):
                gate.reactor(project, {'.': 'pom'})


class EvidenceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.project = Path(self.tmp.name)
        self.policy = {'modules': {'.': 'pom', 'a': ['surefire', 'failsafe'], 'b': ['surefire'],
                                   'resources': 'resources'}}
        for module in ('a', 'b'):
            self.write(f'{module}/target/surefire-reports/TEST-ok.xml', SUITE)
            self.write(f'{module}/target/jacoco.exec', b'\x01\xc0\xc0\x10\x07test-data')
            self.write(f'{module}/target/classes/example/Example.class', b'class')
            self.write(f'{module}/target/site/jacoco/jacoco.xml', self.report())
        self.write('a/target/failsafe-reports/TEST-ok.xml', SUITE)
        jar = self.project / 'resources/target/resources.jar'
        jar.parent.mkdir(parents=True)
        with ZipFile(jar, 'w') as f:
            f.writestr('resource.txt', 'resource only')

    def write(self, name, data):
        output = self.project / name
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(data)
        os.utime(output, ns=(START + 1_000_000_000,) * 2)
        return output

    def report(self, stamp=START // 10**6, covered=True):
        mi, ci = (0, 1) if covered else (1, 0)
        counters = ''.join(f'<counter type="{kind}" missed="{mi}" covered="{ci}"/>'
                           for kind in ('INSTRUCTION', 'LINE'))
        return (f'<report name="fixture"><sessioninfo id="agent" start="{stamp}" dump="{stamp + 1}"/>'
                f'<package name="example"><class name="example/Example" sourcefilename="Example.java">{counters}</class>'
                f'<sourcefile name="Example.java"><line nr="2" mi="{mi}" ci="{ci}" mb="0" cb="0"/>'
                f'{counters}</sourcefile></package>{counters}</report>').encode()

    def collect(self, regenerate=None):
        with contextlib.redirect_stdout(io.StringIO()):
            return gate.collect(self.project, self.policy, START, END, regenerate)

    def test_multiple_modules_and_explicit_na(self):
        evidence, sources, failed = self.collect()
        self.assertFalse(failed)
        self.assertEqual(len(evidence), 7)
        self.assertEqual(set(sources), {'a/src/main/java', 'b/src/main/java'})

    def test_missing_required_failsafe(self):
        (self.project / 'a/target/failsafe-reports/TEST-ok.xml').unlink()
        with self.assertRaisesRegex(ValueError, 'missing failsafe reports'):
            self.collect()

    def test_skip_is_not_passing_test(self):
        self.write('b/target/surefire-reports/TEST-ok.xml',
                   SUITE.replace(b'<testcase/>', b'<testcase><skipped/></testcase>').replace(b'skipped="0"', b'skipped="1"'))
        with self.assertRaisesRegex(ValueError, 'test skips'):
            self.collect()

    def test_missing_exec_and_fresh_report_with_old_session(self):
        original = 'b/target/jacoco.exec'
        (self.project / original).unlink()
        with self.assertRaisesRegex(FileNotFoundError, 'jacoco.exec'):
            self.collect()
        self.write(original, b'\x01\xc0\xc0\x10\x07test-data')
        self.write('b/target/site/jacoco/jacoco.xml', self.report(START // 10**6 - 1))
        with self.assertRaisesRegex(ValueError, 'stale JaCoCo sessions'):
            self.collect()

    def test_stale_file_mtime(self):
        path = self.project / 'a/target/jacoco.exec'
        os.utime(path, ns=(START - 1,) * 2)
        with self.assertRaisesRegex(ValueError, 'evidence outside this build'):
            self.collect()

    def test_missing_class_and_inconsistent_report(self):
        path = self.write('a/target/classes/example/Missing.class', b'class')
        with self.assertRaisesRegex(ValueError, 'class inventory differs'):
            self.collect()
        path.unlink()
        alternate = self.write('independent.xml', self.report(covered=False))
        with self.assertRaisesRegex(ValueError, 'reports disagree'):
            self.collect(lambda *_: alternate)

    def test_overall_shortfall(self):
        self.write('b/target/site/jacoco/jacoco.xml', self.report(covered=False))
        self.assertTrue(self.collect()[2])

    def test_missing_executable_data_is_an_error_not_na(self):
        start = START // 10**6
        self.write('b/target/site/jacoco/jacoco.xml', (
            f'<report><sessioninfo id="agent" start="{start}" dump="{start + 1}"/>'
            '<package name="example"><class name="example/Example" sourcefilename="Example.java"/>'
            '<sourcefile name="Example.java"/></package></report>').encode())
        with self.assertRaisesRegex(ValueError, 'no executable lines in Java module'):
            self.collect()


class ChangedAndCriticalTest(unittest.TestCase):
    a = 'a/src/main/java/example/Example.java'
    b = 'b/src/main/java/example/Example.java'
    source = 'package example;\nclass Example {\n    static final int CONSTANT = 1;\n    int value() { return 1; }\n}\n'

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.call('init', '-q')
        self.call('config', 'user.name', 'Fixture')
        self.call('config', 'user.email', 'fixture@example.invalid')
        for source in (self.a, self.b):
            path = self.root / source
            path.parent.mkdir(parents=True)
            path.write_text(self.source)
        self.git = gate.jacoco.Git(self.root)
        self.base = self.commit()
        self.policy = {'security_critical': [self.a]}
        self.rows = {'a/src/main/java': {b'example/Example.java': {4: (0, 1)}},
                     'b/src/main/java': {b'example/Example.java': {4: (0, 1)}}}

    def call(self, *args):
        return subprocess.run(['git', '-C', str(self.root), *args], check=True, capture_output=True)

    def commit(self):
        self.call('add', '-A')
        self.call('commit', '-qm', 'Fixture')
        return self.git.commit('HEAD')

    def change(self, name, old, new):
        path = self.root / name
        path.write_text(path.read_text().replace(old, new))

    def evaluate(self, head, **kwargs):
        with contextlib.redirect_stdout(io.StringIO()):
            return gate.coverage_gates(self.git, self.base, head, self.policy, self.rows, **kwargs)

    def test_changed_coverage_multimodule_pass_and_fail(self):
        self.change(self.a, 'return 1', 'return 2')
        self.change(self.b, 'return 1', 'return 2')
        head = self.commit()
        self.assertEqual(self.evaluate(head), gate.PASS)
        self.rows['b/src/main/java'][b'example/Example.java'][4] = (1, 0)
        self.assertEqual(self.evaluate(head), gate.FAIL)

    def test_critical_coverage_threshold_and_removal(self):
        self.change(self.b, 'return 1', 'return 2')
        head = self.commit()
        self.rows['a/src/main/java'][b'example/Example.java'][4] = (1, 0)
        self.assertEqual(self.evaluate(head), gate.FAIL)
        (self.root / self.a).unlink()
        with self.assertRaisesRegex(ValueError, 'critical source deleted'):
            self.evaluate(self.commit())
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(gate.threshold('boundary', 19, 20, 95), gate.PASS)
            self.assertEqual(gate.threshold('boundary', 18, 19, 95), gate.FAIL)

    def test_pure_nonexecutable_change_is_na_but_mixed_change_uses_executable_threshold(self):
        self.change(self.a, 'CONSTANT = 1', 'CONSTANT = 2')
        self.assertEqual(self.evaluate(self.commit()), gate.NA)
        self.change(self.b, 'return 1', 'return 2')
        self.assertEqual(self.evaluate(self.commit()), gate.PASS)

    def test_uncovered_changed_executable_line_fails(self):
        self.change(self.a, 'return 1', 'return 2')
        self.rows['a/src/main/java'][b'example/Example.java'][4] = (1, 0)
        self.assertEqual(self.evaluate(self.commit()), gate.FAIL)

    def test_deleted_critical_source_is_error_not_na(self):
        (self.root / self.a).unlink()
        with self.assertRaisesRegex(ValueError, 'critical source deleted'):
            self.evaluate(self.commit())

    def test_pure_line_removal_fails_not_na(self):
        self.change(self.a, '    static final int CONSTANT = 1;\n', '')
        self.assertEqual(self.evaluate(self.commit()), gate.FAIL)

    def test_no_java_change_is_explicit_na(self):
        (self.root / 'README').write_text('non-Java change')
        self.assertEqual(self.evaluate(self.commit()), gate.NA)

    def test_same_commit_in_comparison_mode_is_explicit_na(self):
        self.assertEqual(self.evaluate(self.base), gate.NA)

    def test_same_commit_nightly_skips_only_changed_coverage(self):
        self.assertEqual(self.evaluate(self.base, no_changed_comparison=True), gate.PASS)
        self.rows['a/src/main/java'][b'example/Example.java'][4] = (1, 0)
        self.assertEqual(self.evaluate(self.base, no_changed_comparison=True), gate.FAIL)

    def test_no_comparison_mode_rejects_different_commits(self):
        (self.root / 'README').write_text('different commit')
        with self.assertRaisesRegex(ValueError, 'requires identical base and head'):
            self.evaluate(self.commit(), no_changed_comparison=True)

    def test_module_descriptor_is_nonexecutable_and_mixed_code_uses_threshold(self):
        descriptor = self.root / "a/src/main/java/module-info.java"
        descriptor.write_text("module example.a { exports example; }\n")
        self.assertEqual(self.evaluate(self.commit()), gate.NA)
        self.change(self.a, "return 1", "return 2")
        self.assertEqual(self.evaluate(self.commit()), gate.PASS)

    def test_added_java_source_still_requires_mappings_and_coverage(self):
        source = self.root / "a/src/main/java/example/Other.java"
        source.write_text("package example;\nclass Other { int value() { return 1; } }\n")
        head = self.commit()
        with self.assertRaisesRegex(gate.jacoco.InputError, "no matching JaCoCo source"):
            self.evaluate(head)
        self.rows["a/src/main/java"][b"example/Other.java"] = {2: (1, 0)}
        self.assertEqual(self.evaluate(head), gate.FAIL)
        self.rows["a/src/main/java"][b"example/Other.java"] = {2: (0, 1)}
        self.assertEqual(self.evaluate(head), gate.PASS)

    def test_module_descriptor_cannot_hide_executable_rows_or_nested_sources(self):
        descriptor = self.root / "a/src/main/java/module-info.java"
        descriptor.write_text("module example.a { exports example; }\n")
        self.rows["a/src/main/java"][b"module-info.java"] = {1: (0, 1)}
        with self.assertRaisesRegex(gate.jacoco.InputError, "executable JaCoCo rows for module descriptor"):
            self.evaluate(self.commit())
        del self.rows["a/src/main/java"][b"module-info.java"]
        descriptor.unlink()
        (self.root / "a/src/main/java/example/module-info.java").write_text("invalid nested source\n")
        with self.assertRaisesRegex(gate.jacoco.InputError, "no matching JaCoCo source"):
            self.evaluate(self.commit())

    def test_missing_changed_source_mapping_is_an_error_not_na(self):
        self.change(self.b, 'return 1', 'return 2')
        self.rows['b/src/main/java'].clear()
        with self.assertRaisesRegex(gate.jacoco.InputError, 'no matching JaCoCo source'):
            self.evaluate(self.commit())


class AcceptedNaOutcomeTests(unittest.TestCase):
    """Aggregation only; fresh-report, mapping and threshold guards are exercised above."""

    def test_na_is_accepted_only_after_other_required_gates_pass(self):
        cases = ((gate.PASS, gate.PASS, gate.PASS),
                 (gate.FAIL, gate.PASS, gate.FAIL),
                 (gate.PASS, gate.FAIL, gate.FAIL),
                 (gate.ERROR, gate.PASS, gate.ERROR))
        for security, mutation, expected in cases:
            with self.subTest(security=security, mutation=mutation), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                policy_file = root / "policy.json"
                policy_file.write_text("{}")
                args = SimpleNamespace(repo=root, head="1" * 40, base="2" * 40, build="unit",
                                       candidate_policy=policy_file, no_changed_comparison=False,
                                       isolated=False, scanner=Path("scanner"), deep=True)
                git = Mock()
                git.commit.side_effect = lambda ref: (args.head if ref in (args.head, "HEAD") else args.base).encode()
                with contextlib.ExitStack() as stack:
                    stack.enter_context(patch.object(gate.jacoco, "Git", return_value=git))
                    stack.enter_context(patch.object(gate, "load_policy", return_value={"modules": {}}))
                    stack.enter_context(patch.object(gate, "snapshot", return_value=[]))
                    stack.enter_context(patch.object(gate, "reactor"))
                    stack.enter_context(patch.object(gate, "run_maven", return_value=True))
                    collect = stack.enter_context(patch.object(gate, "collect", return_value=({}, {}, False)))
                    stack.enter_context(patch.object(gate, "rebuild_report", return_value=None))
                    stack.enter_context(patch.object(gate, "coverage_gates", return_value=gate.NA))
                    security_check = stack.enter_context(patch.object(gate, "security_gates", return_value=security))
                    mutation_check = stack.enter_context(patch.object(gate, "mutation_gates", return_value=mutation))
                    output = io.StringIO()
                    stack.enter_context(contextlib.redirect_stdout(output))
                    self.assertEqual(gate.main(args), expected)
                    collect.assert_called_once()
                    security_check.assert_called_once()
                    mutation_check.assert_called_once()
                    self.assertEqual("ACCEPTED N/A" in output.getvalue(), expected == gate.PASS)


if __name__ == '__main__':
    unittest.main()
