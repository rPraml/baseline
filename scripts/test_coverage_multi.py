"""Regression tests for the experimental multi-module coverage measurement."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'spikes/java25/coverage'))
from test_changed_coverage import Repo, report
from coverage_multi import main


class MultiCoverageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.path = Path(self.tmp)
        self.repo = Repo(self.path)
        self.roots = ['a/src/main/java', 'b/src/main/java']
        for root in self.roots:
            self.repo.write(root + '/p/C.java', 'package p;\nclass C {\n int f() { return 1; }\n}\n')
        self.base = self.repo.snapshot('base')
        for root in self.roots:
            self.repo.write(root + '/p/C.java', 'package p;\nclass C {\n int f() { return 2; }\n}\n')
        self.head = self.repo.snapshot('head', self.base)

    def module(self, root, covered=True):
        data = report(('p', 'C.java', [(3, int(not covered), int(covered))]))
        path = self.path / (root[0] + '.xml')
        path.write_bytes(data)
        return {'source_root': root, 'report': str(path), 'report_head': self.head,
                'report_sha256': hashlib.sha256(data).hexdigest()}

    def check(self, modules, expected, marker, head=None):
        manifest = self.path / 'manifest.json'
        manifest.write_text(json.dumps(modules), encoding='utf-8')
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            status = main(['--repo', str(self.path), '--base', self.base, '--head', head or self.head,
                           '--manifest', str(manifest)])
        self.assertEqual(status, expected, output.getvalue())
        self.assertIn(marker, output.getvalue())

    def test_positive_and_negative_across_modules(self):
        a, b = self.module(self.roots[0]), self.module(self.roots[1])
        self.check([a, b], 0, 'PASS: 2/2')
        b = self.module(self.roots[1], False)
        self.check([a, b], 1, 'FAIL: 1/2')

    def test_missing_stale_and_overlapping(self):
        a, b = self.module(self.roots[0]), self.module(self.roots[1])
        self.check([a, a], 2, 'overlapping')
        b['report_head'] = self.base
        self.check([a, b], 2, 'report head differs')
        b['report_head'] = self.head
        Path(b['report']).unlink()
        self.check([a, b], 2, 'No such file')

    def test_no_changes_is_not_pass(self):
        a, b = self.module(self.roots[0]), self.module(self.roots[1])
        a['report_head'] = b['report_head'] = self.base
        self.check([a, b], 3, 'N/A:', head=self.base)


if __name__ == '__main__':
    unittest.main()
