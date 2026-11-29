"""Negative controls for consumer model and Central bundle preflight."""
from io import BytesIO
import os
from pathlib import Path
import re
import subprocess
import tempfile
from textwrap import dedent
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import central_release as release


class CentralReleaseTests(unittest.TestCase):
    def test_checkstyle_consumer_pom_accepts_implicit_jar_but_not_other_packaging(self):
        path = next(p for p in release.PAYLOAD if p.endswith('baseline-checkstyle-0.1.0.pom'))
        pom = (release.ROOT / 'baseline-checkstyle/pom.xml').read_bytes()
        release.verify_payload(path, BytesIO(pom.replace(b'<packaging>jar</packaging>', b'')))
        with self.assertRaisesRegex(ValueError, 'expected packaging=jar'):
            release.verify_payload(path, BytesIO(pom.replace(b'<packaging>jar</packaging>', b'<packaging>pom</packaging>')))
        with self.assertRaisesRegex(ValueError, 'missing scm/connection'):
            release.verify_payload(path, BytesIO(pom.replace(b'<connection>', b'<notConnection>')
                                                   .replace(b'</connection>', b'</notConnection>')))

    def test_managed_dependency_requires_an_explicit_version_even_with_bom_import(self):
        path = next(p for p in release.PAYLOAD if p.endswith('/baseline-parent-0.1.0.pom'))
        pom = (release.ROOT / 'baseline-parent/pom.xml').read_bytes()
        release.verify_payload(path, BytesIO(pom))
        for replacement in (None, '', ' \n    '):
            with self.subTest(version=replacement):
                model = ET.fromstring(pom)
                jupiter = next(dep for dep in model.findall('dependencyManagement/dependencies/dependency', release.NS)
                               if dep.findtext('artifactId', namespaces=release.NS) == 'junit-jupiter')
                version = jupiter.find('version', release.NS)
                self.assertEqual(version.text, '${junit.version}')
                if replacement is None:
                    jupiter.remove(version)
                else:
                    version.text = replacement
                message = f'{path}: missing dependency management version for org.junit.jupiter:junit-jupiter'
                with self.assertRaisesRegex(ValueError, re.escape(message)):
                    release.verify_payload(path, BytesIO(ET.tostring(model)))

    def test_profile_managed_dependencies_are_checked_but_regular_dependencies_are_not(self):
        path = next(p for p in release.PAYLOAD if p.endswith('/baseline-parent-0.1.0.pom'))
        pom = (release.ROOT / 'baseline-parent/pom.xml').read_bytes()
        dependency = (b'<dependencies><dependency><groupId>org.junit.jupiter</groupId>'
                      b'<artifactId>junit-jupiter</artifactId></dependency></dependencies>')
        profile = b'<profiles><profile><id>test</id>%s</profile></profiles></project>'
        release.verify_payload(path, BytesIO(pom.replace(b'</project>', profile % dependency)))
        managed = b'<dependencyManagement>' + dependency + b'</dependencyManagement>'
        with self.assertRaisesRegex(ValueError, 'missing dependency management version for org.junit.jupiter:junit-jupiter'):
            release.verify_payload(path, BytesIO(pom.replace(b'</project>', profile % managed)))

    def test_tamper_rejected_before_openpgp_verification(self):
        # Integration rehearsal separately validates real OpenPGP signatures and the Maven payload.
        data = b'verified'
        hashes = {p: release.digest(data) for p in release.PAYLOAD}
        expected = {}
        for path in release.PAYLOAD:
            expected.update({path: data, path + '.asc': b'-----BEGIN PGP SIGNATURE-----\n'})
            expected.update({path + '.' + alg: sum_ for alg, sum_ in release.checksums(data).items()})
        path = next(iter(release.PAYLOAD))
        changed_payload = {**expected, path: b'changed'}
        for alg, sum_ in release.checksums(b'changed').items():
            changed_payload[path + '.' + alg] = sum_
        missing_signature = expected.copy()
        del missing_signature[path + '.asc']
        cases = (
            (changed_payload, 'payload digest differs'),
            (missing_signature, 'unexpected or duplicate ZIP entries'),
            ({**expected, path + '.sha1': b'wrong'}, 'bad sha1 sidecar'),
            ({**expected, path + '.asc': b'not armor'}, 'not ASCII armor'),
        )
        with tempfile.TemporaryDirectory() as temp, patch.object(release, 'verify_payload'), \
                patch.object(release, 'gpg') as gpg:
            bundle = Path(temp) / 'bundle.zip'
            for entries, message in cases:
                with self.subTest(message=message):
                    with ZipFile(bundle, 'w') as zip_:
                        for name, contents in entries.items():
                            zip_.writestr(name, contents)
                    with self.assertRaisesRegex(ValueError, message):
                        release.verify_bundle(bundle, hashes, 'A' * 40)
            gpg.assert_not_called()

    def test_release_credentials_are_declared_only_in_their_dispatch_jobs(self):
        workflows = release.ROOT / '.github/workflows'
        workflow = (workflows / 'central-release.yml').read_text()
        self.assertIn('\non:\n  workflow_dispatch:\n', workflow)
        self.assertNotIn('pull_request', workflow)
        secret_ref = r'\$\{\{ secrets\.([A-Z_]+) \}\}'
        before_sign, signing = workflow.split('\n  sign:\n')
        signing, staging = signing.split('\n  upload:\n')
        self.assertEqual(re.findall(secret_ref, before_sign), [])
        self.assertIn('environment: release-signing', signing)
        self.assertIn('environment: central-staging', staging)
        self.assertEqual(re.findall(secret_ref, signing), ['GPG_PRIVATE_KEY', 'GPG_PASSPHRASE'])
        self.assertEqual(re.findall(secret_ref, staging), ['CENTRAL_USERNAME', 'CENTRAL_PASSWORD'])
        self.assertIn('needs: sign', staging)
        for other in ('pr-validation.yml', 'maven-candidate.yml', 'nightly-candidate.yml'):
            used = re.findall(secret_ref, (workflows / other).read_text())
            self.assertTrue(set(used).isdisjoint(re.findall(secret_ref, workflow)), other)

    def test_signing_aborts_if_private_keyring_creation_fails(self):
        workflow = (release.ROOT / '.github/workflows/central-release.yml').read_text()
        _, signing = workflow.split('      - name: Verify manifest, sign exact bytes and validate ZIP offline\n')
        shell = dedent(signing.split('        run: |\n', 1)[1].split('      - uses:', 1)[0])
        result = subprocess.run(
            ['bash', '--noprofile', '--norc', '-c',
             'mktemp() { return 7; }\ngpg() { echo unexpected-gpg; return 99; }\n' + shell],
            env={'PATH': os.environ['PATH'], 'GPG_PRIVATE_KEY': 'not-a-real-key',
                 'GPG_PASSPHRASE': 'rehearsal-only', 'SIGNER': 'A' * 40},
            text=True, capture_output=True,
        )
        self.assertEqual(result.returncode, 7, result.stderr)
        self.assertNotIn('unexpected-gpg', result.stdout)

    def test_publish_endpoint_not_in_workflow(self):
        workflow = (release.ROOT / '.github/workflows/central-release.yml').read_text()
        self.assertIn('/publisher/upload?publishingType=USER_MANAGED&name=baseline-0.1.0', workflow)
        self.assertNotIn('/publisher/deployment', workflow)
        self.assertNotIn('publishingType=AUTOMATIC', workflow)


if __name__ == '__main__':
    unittest.main()
