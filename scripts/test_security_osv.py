from contextlib import redirect_stdout
from io import StringIO
import json
import os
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
        with self.assertRaisesRegex(ValueError, 'invalid OSV result'):
            self.simulate(0, {'results': [{'packages': []}]})
        with self.assertRaisesRegex(ValueError, 'findings without evidence'):
            self.simulate(1, {'results': []})

    def test_scanner_error_and_bad_report_fail_closed(self):
        with self.assertRaisesRegex(ValueError, 'scanner error'):
            self.simulate(127, {})
        with self.assertRaisesRegex(ValueError, 'invalid OSV report'):
            self.simulate(0, {})

    @staticmethod
    def severity(kind, vector):
        return {'type': kind, 'score': vector}

    @classmethod
    def report(cls, vectors, *, affected=None, group_ids=None):
        ids = group_ids or [f'GHSA-test-{i}' for i in range(len(vectors))]
        vulnerabilities = []
        for advisory, vector in zip(ids, vectors):
            vulnerabilities.append({
                'id': advisory,
                'severity': [cls.severity('CVSS_V3' if vector.startswith('CVSS:3.1/') else 'CVSS_V4', vector)],
                'affected': affected if affected is not None else [],
            })
        return {'results': [{'packages': [{
            'package': {'ecosystem': 'Maven', 'name': 'example:library', 'version': '1.0'},
            'vulnerabilities': vulnerabilities,
            'groups': [{'ids': ids}],
        }]}]}

    def test_version_specific_highest_score_and_threshold_boundaries(self):
        cases = [
            ('CVSS:3.1/a', 'CVSS:4.0/a', 6.9, 9.1, 1, 'FAIL'),
            ('CVSS:3.1/b', 'CVSS:4.0/b', 3.9, 3.9, 0, 'INFO'),
            ('CVSS:3.1/c', 'CVSS:4.0/c', 4.0, 4.0, 0, 'WARNING'),
            ('CVSS:3.1/d', 'CVSS:4.0/d', 6.9, 6.9, 0, 'WARNING'),
            ('CVSS:3.1/e', 'CVSS:4.0/e', 7.0, 6.9, 1, 'FAIL'),
            ('CVSS:3.1/f', 'CVSS:4.0/f', 0.0, 0.0, 0, 'INFO'),
        ]
        for v3, v4, s3, s4, expected, label in cases:
            with self.subTest(v3=v3):
                report = self.report([v3, v4], group_ids=['GHSA-v3', 'GHSA-v4'])
                # Keep each advisory in one scanner group for straightforward attribution.
                report['results'][0]['packages'][0]['groups'] = [
                    {'ids': ['GHSA-v3', 'GHSA-v4']}]
                with (patch.object(gate, 'score_vectors', return_value={v3: s3, v4: s4}) as scorer,
                      redirect_stdout(StringIO()) as output):
                    status, count = gate.evaluate(report, 1)
                self.assertEqual((status, count), (expected, 1))
                self.assertTrue(output.getvalue().startswith(f'{label} OSV'))
                self.assertIn(f'base score {max(s3, s4):.1f}', output.getvalue())
                scorer.assert_called_once_with([v3, v4])

    def test_unscored_and_unsupported_are_fail_closed(self):
        report = self.report(['CVSS:3.1/AV:N'], group_ids=['GHSA-unscored'])
        report['results'][0]['packages'][0]['vulnerabilities'][0]['severity'] = []
        with patch.object(gate, 'score_vectors') as scorer:
            self.assertEqual(gate.evaluate(report, 1), (1, 1))
            scorer.assert_not_called()
        report['results'][0]['packages'][0]['vulnerabilities'][0]['severity'] = [
            self.severity('CVSS_V3', 'CVSS:3.0/AV:N')]
        self.assertEqual(list(gate.findings(report))[0][2], set())

    def test_matching_unrelated_and_ambiguous_affected_records(self):
        package = {'name': 'example:library', 'version': '1.0'}
        vector = 'CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H'
        vuln = {'severity': [], 'affected': [
            {'package': {'ecosystem': 'Maven', 'name': 'elsewhere:other'},
             'severity': [self.severity('CVSS_V3', vector)]},
            {'package': {'ecosystem': 'Maven', 'name': 'example:library'},
             'severity': [self.severity('CVSS_V3', vector)]}]}
        scores, uncertain = gate.attributable(vuln, package)
        self.assertEqual((scores, uncertain), ({vector}, set()))
        vuln['affected'].append({'package': {'ecosystem': 'Maven', 'name': 'example:library'},
                                 'severity': [self.severity('CVSS_V3', vector)]})
        self.assertEqual(gate.attributable(vuln, package), (set(), {vector}))
        vuln['affected'][1]['versions'] = ['1.0']
        self.assertEqual(gate.attributable(vuln, package), ({vector}, {vector}))

    @unittest.skipUnless(os.environ.get('BASELINE_CVSS_MODULE'), 'pinned CVSS calculator not provisioned')
    def test_real_cvss_calculator_ignores_non_base_modifiers_and_rejects_invalid_vectors(self):
        v3 = 'CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H/E:U/RL:O/RC:U'
        v4 = 'CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:N/VI:N/VA:N/SC:N/SI:L/SA:N/E:U'
        self.assertEqual(gate.score_vectors([v3, v4]), {v3: 10.0, v4: 6.9})
        for vector in ('CVSS:4.0/AV:N', v3 + '/AV:A'):
            with self.subTest(vector=vector), self.assertRaisesRegex(ValueError, 'vector validation'):
                gate.score_vectors([vector])

    @unittest.skipUnless(os.environ.get('BASELINE_CVSS_MODULE'), 'pinned CVSS calculator not provisioned')
    def test_real_scores_cross_warning_and_blocking_boundaries(self):
        cases = (
            ('AV:N/AC:H/PR:H/UI:R/S:U/C:L/I:L/A:L', 3.9, 'INFO', 0),
            ('AV:N/AC:H/PR:N/UI:N/S:C/C:N/I:N/A:L', 4.0, 'WARNING', 0),
            ('AV:N/AC:L/PR:H/UI:R/S:C/C:N/I:L/A:H', 6.9, 'WARNING', 0),
            ('AV:N/AC:H/PR:N/UI:N/S:U/C:L/I:L/A:H', 7.0, 'FAIL', 1),
        )
        for metrics, score, level, exit_code in cases:
            with self.subTest(score=score), redirect_stdout(StringIO()) as output:
                self.assertEqual(gate.evaluate(self.report([f'CVSS:3.1/{metrics}']), 1), (exit_code, 1))
                self.assertTrue(output.getvalue().startswith(f'{level} OSV '))
                self.assertIn(f'base score {score:.1f}', output.getvalue())


if __name__ == '__main__':
    unittest.main()
