"""Negative controls for consumer model and Central bundle preflight."""
from io import BytesIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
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

    def test_publish_endpoint_not_in_workflow(self):
        workflow = (release.ROOT / '.github/workflows/central-release.yml').read_text()
        self.assertIn('/publisher/upload?publishingType=USER_MANAGED&name=baseline-0.1.0', workflow)
        self.assertNotIn('/publisher/deployment', workflow)
        self.assertNotIn('publishingType=AUTOMATIC', workflow)


if __name__ == '__main__':
    unittest.main()
