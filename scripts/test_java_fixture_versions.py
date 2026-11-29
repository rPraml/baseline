"""Regression guards for current-version probes and native-builder process detection."""
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile
import importlib.util

import java_fixture_versions as versions

spec = importlib.util.spec_from_file_location("boot_native_probe", Path(__file__).with_name("probe-boot-native.py"))
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class FixtureVersionTests(unittest.TestCase):
    def test_current_stable_reference(self):
        self.assertEqual("4.2.0", versions.boot_version())
        self.assertEqual("1.30.2", versions.pit_version())

    def test_missing_or_unresolved_property_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            pom = Path(directory) / "pom.xml"
            for body in ("", "<v>${inherited}</v>", "<v> 4.2.0 </v>"):
                pom.write_text(f'<project xmlns="{versions.NS["m"]}"><properties>{body}</properties></project>')
                with self.assertRaises(ValueError):
                    versions.property_value(pom, "v")

    def test_stale_artifacts_cannot_fake_latest_compatibility(self):
        with tempfile.TemporaryDirectory() as directory:
            artifact = Path(directory) / "boot.jar"
            with ZipFile(artifact, "w") as archive:
                archive.writestr("BOOT-INF/lib/spring-boot-4.0.10.jar", b"old")
            with self.assertRaisesRegex(ValueError, "Stale/mismatched"):
                versions.require_current_boot_archive(artifact)
            with ZipFile(artifact, "w") as archive:
                archive.writestr(f"BOOT-INF/lib/spring-boot-{versions.boot_version()}.jar", b"new")
            versions.require_current_boot_archive(artifact)

    def test_only_actual_native_build_processes_block(self):
        self.assertTrue(probe.native_process("/sdk/bin/native-image --module example.app"))
        self.assertTrue(probe.native_process("java -Xmx2g com.oracle.svm.hosted.NativeImageGeneratorRunner"))
        self.assertFalse(probe.native_process("python3 probe.py --native-image /sdk/bin/native-image"))
        self.assertFalse(probe.native_process("bash -c 'native-image --version'"))
        self.assertFalse(probe.native_process("java org.codehaus.plexus.classworlds.launcher.Launcher"))


if __name__ == "__main__":
    unittest.main()
