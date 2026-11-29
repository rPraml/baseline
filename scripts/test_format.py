import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("format.py")


class FormatterScopeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "scripts").mkdir()
        shutil.copy(SCRIPT, self.root / "scripts/format.py")
        wrapper = self.root / "spikes/java25/qodana/format"
        wrapper.parent.mkdir(parents=True)
        wrapper.write_text("#!/usr/bin/env python3\n"
                           "import pathlib, sys\n"
                           "files=list(pathlib.Path(sys.argv[2]).rglob('*'))\n"
                           "files=[p for p in files if p.is_file()]\n"
                           "assert all('target' not in p.parts for p in files)\n"
                           "bad=any(p.read_bytes() == b'bad' for p in files)\n"
                           "if sys.argv[1] == 'write':\n"
                           " for p in files: p.write_bytes(b'good')\n"
                           "sys.exit(1 if bad and sys.argv[1] == 'check' else 0)\n")
        wrapper.chmod(0o755)
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)

    def file(self, name, content):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content)
        return p

    def add(self, *paths):
        subprocess.run(["git", "add", "-f", "--", *paths], cwd=self.root, check=True)

    def run_format(self, mode):
        return subprocess.run(["python3", str(self.root / 'scripts/format.py'), mode], capture_output=True)

    def test_check_write_and_generated_scope(self):
        java = self.file('src/Main.java', b'bad')
        xml = self.file('pom.xml', b'good')
        generated = self.file('target/generated/G.java', b'bad')
        untracked = self.file('src/Other.java', b'bad')
        self.add('src/Main.java', 'pom.xml', 'target/generated/G.java')
        self.assertEqual(self.run_format('check').returncode, 1)
        self.assertEqual(java.read_bytes(), b'bad')
        self.assertEqual(self.run_format('write').returncode, 0)
        self.assertEqual(java.read_bytes(), b'good')
        self.assertEqual(xml.read_bytes(), b'good')
        self.assertEqual(generated.read_bytes(), b'bad')
        self.assertEqual(untracked.read_bytes(), b'bad')
        self.assertEqual(self.run_format('check').returncode, 0)
        self.assertEqual(self.run_format('write').returncode, 0)
        self.assertEqual(java.read_bytes(), b'good')

    def test_missing_and_symlink_fail_closed(self):
        p = self.file('Main.java', b'good')
        self.add('Main.java')
        p.unlink()
        self.assertEqual(self.run_format('check').returncode, 2)
        outside = self.file('outside', b'good')
        p.symlink_to(outside)
        self.assertEqual(self.run_format('write').returncode, 2)
        self.assertEqual(outside.read_bytes(), b'good')

    def test_empty_fails(self):
        self.assertEqual(self.run_format('check').returncode, 2)


if __name__ == '__main__':
    unittest.main()
