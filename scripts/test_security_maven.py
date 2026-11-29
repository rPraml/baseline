import json
import unittest
from contextlib import redirect_stdout
from io import StringIO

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
        self.allowed = {'Apache-2.0'}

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


if __name__ == '__main__':
    unittest.main()
