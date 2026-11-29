import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name('local_modes.py')


class LocalModesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.project = self.root / 'external project'
        self.project.mkdir()
        (self.project / 'pom.xml').write_text('<project/>')
        self.maven = self.root / 'mvn'
        self.maven.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > args\nexit "${TEST_EXIT:-0}"\n')
        self.maven.chmod(0o755)

    def run_mode(self, mode, **kwargs):
        env = os.environ.copy()
        env.update(kwargs)
        return subprocess.run([sys.executable, str(SCRIPT), mode, '--project', str(self.project),
                               '--maven', str(self.maven), '--timeout', '15'],
                              capture_output=True, text=True, env=env, timeout=20)

    def test_fast_runs_in_external_project(self):
        result = self.run_mode('fast')
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn('PASS Maven lifecycle', result.stdout)
        self.assertIn('N/A required PR', result.stdout)
        self.assertEqual((self.project / 'args').read_text().splitlines(),
                         ['-B', '-f', str(self.project / 'pom.xml'), 'test'])

    def test_verify_and_deep_fail_closed_even_when_maven_passes(self):
        for mode in ('verify', 'deep'):
            with self.subTest(mode=mode):
                result = self.run_mode(mode)
                self.assertEqual(result.returncode, 1)
                self.assertIn('PASS Maven lifecycle', result.stdout)
                self.assertIn('ERROR full Baseline Verify not established', result.stdout)
                self.assertIn('EXTERNAL BLOCKER', result.stdout)
                self.assertEqual((self.project / 'args').read_text().splitlines()[-2:], ['clean', 'verify'])
        self.assertIn('-Pbaseline-pitest', (self.project / 'args').read_text().splitlines())
        self.assertIn('ERROR PIT execution not independently verified', result.stdout)
        self.assertIn('ERROR native and other release checks not run', result.stdout)

    def test_failure_and_execution_error(self):
        result = self.run_mode('fast', TEST_EXIT='3')
        self.assertEqual(result.returncode, 1)
        self.assertIn('FAIL Maven lifecycle', result.stdout)
        self.maven.unlink()
        result = self.run_mode('verify')
        self.assertEqual(result.returncode, 2)
        self.assertIn('ERROR Maven', result.stdout)

    def test_timeout(self):
        self.maven.write_text('#!/bin/sh\nexec sleep 5\n')
        result = subprocess.run([sys.executable, str(SCRIPT), 'fast', '--project', str(self.project),
                                 '--maven', str(self.maven), '--timeout', '1'],
                                text=True, capture_output=True, timeout=5)
        self.assertEqual(result.returncode, 2)
        self.assertIn('ERROR Maven lifecycle', result.stdout)

    @unittest.skipUnless(shutil.which('mvn'), 'Maven unavailable')
    def test_real_maven_external_positive_and_negative(self):
        # POM packaging avoids downloads for the test lifecycle, even in a fresh cache.
        pom = self.project / 'pom.xml'
        pom.write_text('<project xmlns="http://maven.apache.org/POM/4.0.0"><modelVersion>4.0.0</modelVersion>'
                       '<groupId>example</groupId><artifactId>local-mode</artifactId><version>1</version>'
                       '<packaging>pom</packaging></project>')
        command = [sys.executable, str(SCRIPT), 'fast', '--project', str(self.project),
                   '--maven', shutil.which('mvn'), '--timeout', '45']
        env = os.environ.copy()
        env['MAVEN_OPTS'] = '-Dmaven.repo.local=' + str(self.root / 'repo')
        positive = subprocess.run(command, capture_output=True, text=True, env=env, timeout=50)
        self.assertEqual(positive.returncode, 0, positive.stdout + positive.stderr)
        pom.write_text('<not-a-pom/>')
        negative = subprocess.run(command, capture_output=True, text=True, env=env, timeout=50)
        self.assertEqual(negative.returncode, 1, negative.stdout + negative.stderr)
        self.assertIn('FAIL Maven lifecycle', negative.stdout)


if __name__ == '__main__':
    unittest.main()
