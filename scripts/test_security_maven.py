import json
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

import security_maven as gate


class SecurityMavenTest(unittest.TestCase):
    def setUp(self):
        self.root = ('example', 'app', '1.0', '')
        self.transitive = ('org.example', 'library', '2.0', '')
        self.tree = {
            'groupId': self.root[0], 'artifactId': self.root[1], 'version': self.root[2],
            'children': [{
                'groupId': self.transitive[0], 'artifactId': self.transitive[1], 'version': self.transitive[2],
                'children': [],
            }],
        }
        self.component = {
            'purl': 'pkg:maven/org.example/library@2.0',
            'licenses': [{'license': {'id': 'Apache-2.0'}}],
        }
        self.bom = {
            'bomFormat': 'CycloneDX',
            'metadata': {'component': {'purl': 'pkg:maven/example/app@1.0'}},
            'components': [self.component],
        }
        self.allowed = set()

    def check(self, bom=None):
        with redirect_stdout(StringIO()):
            return gate.check(json.dumps(self.bom if bom is None else bom).encode(),
                              [self.tree], self.allowed)

    def test_resolved_transitive_cyclonedx_and_license_pass(self):
        self.assertEqual(self.check(), (True, 1))

    def test_missing_transitive_inventory_rejected(self):
        bom = dict(self.bom, components=[])
        with self.assertRaisesRegex(ValueError, 'missing from BOM'):
            self.check(bom)

    def test_unknown_license_rejected(self):
        self.component['licenses'] = [{'license': {'name': 'Unrecognized License'}}]
        self.assertFalse(self.check()[0])

    def test_disallowed_license_rejected(self):
        self.component['licenses'] = [{'license': {'id': 'GPL-3.0-only'}}]
        self.assertFalse(self.check()[0])

    def test_mixed_allowed_and_disallowed_licenses_rejected(self):
        self.component['licenses'] = [
            {'license': {'id': 'Apache-2.0'}},
            {'license': {'id': 'GPL-3.0-only'}},
        ]
        self.assertFalse(self.check()[0])

    def test_global_epl_licenses_apply_to_transitive_test_dependencies(self):
        child = self.tree['children'][0]
        parent = dict(child, artifactId='test-runner', scope='test', children=[dict(child, scope='test')])
        self.tree['children'] = [parent]
        self.bom['components'].append({'purl': 'pkg:maven/org.example/test-runner@2.0',
                                       'licenses': [{'license': {'id': 'MIT'}}]})
        for license_id in ('EPL-1.0', 'EPL-2.0'):
            with self.subTest(license_id=license_id):
                self.component['licenses'] = [{'license': {'id': license_id}}]
                self.assertTrue(self.check()[0])

    def test_previously_approved_bsd_licenses_are_preserved(self):
        for license_id in ('BSD-2-Clause', 'BSD-3-Clause'):
            with self.subTest(license_id=license_id):
                self.component['licenses'] = [{'license': {'id': license_id}}]
                self.assertTrue(self.check()[0])

    def test_spdx_or_and_and_nesting_use_their_real_semantics(self):
        cases = {
            'EPL-2.0 OR GPL-3.0-only': True,
            'Apache-2.0 AND MIT': True,
            'Apache-2.0 AND GPL-3.0-only': False,
            '(Apache-2.0 AND MIT) OR GPL-3.0-only': True,
            'Apache-2.0 AND (MIT OR GPL-3.0-only)': True,
            '(Apache-2.0 OR GPL-3.0-only) AND MIT': True,
            '(Apache-2.0 OR GPL-3.0-only) AND GPL-3.0-only': False,
        }
        for expression, expected in cases.items():
            with self.subTest(expression=expression):
                self.component['licenses'] = [{'expression': expression}]
                self.assertEqual(self.check()[0], expected)

    def test_with_is_treated_as_a_whole_license_and_exception_term(self):
        self.component['licenses'] = [{'expression': 'GPL-2.0-only WITH Classpath-exception-2.0'}]
        self.assertFalse(self.check()[0])
        self.component['licenses'] = [{'expression': 'Apache-2.0 WITH Classpath-exception-2.0'}]
        self.assertFalse(self.check()[0])

    def test_unknown_custom_and_manual_review_licenses_are_rejected(self):
        cases = [
            [{'license': {'name': 'Unrecognized License'}}],
            [{'expression': 'LicenseRef-Custom'}],
            [{'expression': 'DocumentRef-project:LicenseRef-Custom'}],
            [{'expression': 'MIT OR UnknownThing'}],
            [{'expression': 'GPL-3.0-only'}],
            [{'expression': 'LGPL-2.1-only'}],
            [{'expression': 'AGPL-3.0-only'}],
        ]
        for licenses in cases:
            with self.subTest(licenses=licenses):
                self.component['licenses'] = licenses
                self.assertFalse(self.check()[0])

    def test_flat_multiple_licenses_are_ambiguous_without_evidence(self):
        self.component['licenses'] = [
            {'license': {'id': 'Apache-2.0'}},
            {'license': {'id': 'MIT'}},
        ]
        self.assertFalse(self.check()[0])

    def test_current_logback_evidence_is_not_a_blanket_license_approval(self):
        evidence = json.loads(gate.EVIDENCE.read_text())
        for artifact in ("logback-classic", "logback-core"):
            purl = f"pkg:maven/ch.qos.logback/{artifact}@1.6.6?type=jar"
            record = evidence[purl]
            component = {"purl": purl, "licenses": [{"license": {"id": x}} for x in record["ids"]],
                         "hashes": [{"alg": "SHA-256", "content": record["sha256"]}]}
            self.assertEqual(gate.declared_expression(component, evidence),
                             ("EPL-2.0 OR LGPL-2.1-only", record["source"]))
            component["hashes"][0]["content"] = "0" * 64
            self.assertEqual(gate.declared_expression(component, evidence), (None, None))

    def test_pinned_evidence_requires_matching_artifact_sha_purl_and_flat_ids(self):
        purl = 'pkg:maven/org.example/library@2.0?type=jar'
        record = {
            'sha256': 'a' * 64,
            'ids': ['EPL-2.0', 'GPL-2.0-with-classpath-exception'],
            'spdx': 'EPL-2.0 OR GPL-2.0-only WITH Classpath-exception-2.0',
            'source': 'https://example.invalid/pom.xml',
        }
        self.component.update({
            'purl': purl,
            'hashes': [{'alg': 'SHA-256', 'content': record['sha256']}],
            'licenses': [
                {'license': {'id': 'EPL-2.0'}},
                {'license': {'id': 'GPL-2.0-with-classpath-exception'}},
            ],
        })
        evidence = {purl: record}

        def check_with_evidence():
            with patch.object(type(gate.EVIDENCE), 'read_text', return_value=json.dumps(evidence)):
                return self.check()

        self.assertTrue(check_with_evidence()[0])

        for mismatch in ('sha', 'purl', 'ids'):
            with self.subTest(mismatch=mismatch):
                if mismatch == 'sha':
                    self.component['hashes'][0]['content'] = 'b' * 64
                elif mismatch == 'purl':
                    evidence = {purl + '&classifier=sources': record}
                else:
                    self.component['licenses'][1]['license']['id'] = 'MIT'
                self.assertFalse(check_with_evidence()[0])
                self.component.update({
                    'purl': purl,
                    'hashes': [{'alg': 'SHA-256', 'content': record['sha256']}],
                    'licenses': [
                        {'license': {'id': 'EPL-2.0'}},
                        {'license': {'id': 'GPL-2.0-with-classpath-exception'}},
                    ],
                })


if __name__ == '__main__':
    unittest.main()
