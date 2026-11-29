import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import security_osv as gate


class SecurityOsvTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.bom = self.root / 'bom.json'
        self.scanner = self.root / 'scanner'
        self.scanner.write_bytes(b'test scanner')
        self.valid = {'bomFormat': 'CycloneDX', 'components': [
            {'purl': 'pkg:maven/example/library@1.0'}]}
        self.save(self.valid)

    def save(self, value):
        self.bom.write_text(json.dumps(value), encoding='utf-8')

    def test_inventory_positive(self):
        self.assertEqual(gate.validate_bom(self.bom), 1)

    def test_invalid_inventories(self):
        for value in ({}, {'bomFormat': 'CycloneDX', 'components': []},
                      {'bomFormat': 'CycloneDX', 'components': [{}]},
                      {'bomFormat': 'CycloneDX', 'components': [{'purl': 'pkg:maven/a/b'}]},
                      {'bomFormat': 'CycloneDX', 'components': [{'purl': 'pkg:npm/a@1'}]}):
            with self.subTest(value=value):
                self.save(value)
                with self.assertRaises(ValueError):
                    gate.validate_bom(self.bom)

    def test_wrong_binary_rejected(self):
        with self.assertRaisesRegex(ValueError, 'digest'):
            gate.run(self.bom, self.scanner)

    def simulate(self, status, report):
        def call(args, **kwargs):
            Path(args[args.index('--output-file') + 1]).write_text(json.dumps(report), encoding='utf-8')
            return type('Result', (), {'returncode': status})()
        digest = gate.hashlib.sha256(self.scanner.read_bytes()).hexdigest()
        with patch.object(gate, 'OSV_SHA256', digest), patch.object(gate.subprocess, 'run', side_effect=call):
            return gate.run(self.bom, self.scanner)

    def test_no_findings_is_scan_pass_only(self):
        self.assertEqual(self.simulate(0, {'results': []}), 0)

    def test_findings_fail_even_on_inconsistent_exit(self):
        self.assertEqual(self.simulate(0, {'results': [{'packages': []}]}), 1)
        self.assertEqual(self.simulate(1, {'results': []}), 1)

    def test_scanner_error_and_bad_report_fail_closed(self):
        with self.assertRaisesRegex(ValueError, 'scanner error'):
            self.simulate(127, {})
        with self.assertRaisesRegex(ValueError, 'invalid OSV report'):
            self.simulate(0, {})


if __name__ == '__main__':
    unittest.main()
