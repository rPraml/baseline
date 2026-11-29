"""Structural regression guards; real positive/negative builds live in the fixture verifiers."""
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
NS = {"m": "http://maven.apache.org/POM/4.0.0"}


class JavaDefaultsTests(unittest.TestCase):
    def setUp(self):
        self.parent = ET.parse(ROOT / "baseline-parent/pom.xml")

    def test_release_timestamp_is_not_a_shared_default(self):
        for pom in ROOT.rglob("pom.xml"):
            if "target" in pom.parts:
                continue
            with self.subTest(pom=pom.relative_to(ROOT)):
                self.assertIsNone(ET.parse(pom).find(".//m:project.build.outputTimestamp", NS))

    def test_minimum_only_ranges_and_overridable_release(self):
        self.assertEqual("[25,)", self.parent.findtext(".//m:requireJavaVersion/m:version", namespaces=NS))
        self.assertEqual("[4.0.0-rc-7,)", self.parent.findtext(".//m:requireMavenVersion/m:version", namespaces=NS))
        self.assertEqual("25", self.parent.findtext("./m:properties/m:maven.compiler.release", namespaces=NS))
        compiler = self.parent.find(".//m:plugin[m:artifactId='maven-compiler-plugin']/m:configuration", NS)
        self.assertEqual("${maven.compiler.release}", compiler.findtext("m:release", namespaces=NS))
        self.assertEqual("true", compiler.findtext("m:failOnWarning", namespaces=NS))

    def test_only_justified_compiler_access(self):
        args = [node.text for node in self.parent.findall(".//m:compilerArgs/m:arg", NS)]
        access = [arg for arg in args if "--add-" in arg]
        self.assertEqual(10, len(access))
        self.assertIn("-J--add-exports=jdk.compiler/com.sun.tools.javac.code=ALL-UNNAMED", access)
        self.assertIn("-J--add-opens=jdk.compiler/com.sun.tools.javac.comp=ALL-UNNAMED", access)
        self.assertNotIn("-J--add-opens=jdk.compiler/com.sun.tools.javac.code=ALL-UNNAMED", access)
        self.assertNotIn("-J--add-exports=jdk.compiler/com.sun.tools.javac.comp=ALL-UNNAMED", access)
        self.assertTrue(all(arg.startswith("-J") for arg in access))
        self.assertIn("-Werror", args)
        self.assertFalse(self.parent.findall(".//m:useModulePath", NS))
        self.assertEqual("75", self.parent.findtext(".//m:mutationThreshold", namespaces=NS))
        self.assertEqual(["jpms-runtime"], [n.text for n in self.parent.findall(".//m:excludedGroups/m:param", NS)])

    def test_jpms_descriptor_is_recommended_not_enforced(self):
        profiles = [p.findtext("m:id", namespaces=NS) for p in self.parent.findall("./m:profiles/m:profile", NS)]
        self.assertNotIn("baseline-jpms", profiles)
        self.assertNotIn("requireFilesExist", [node.tag.split("}")[-1]
                                               for node in self.parent.findall(".//m:requireFilesExist", NS)])

    def test_positive_modules_have_no_split_production_packages(self):
        modules = [ROOT / "fixtures" / name for name in
                   ("processor", "broken-processor", "generic-positive", "spring-boot-positive",
                    "multi-module/catalog", "multi-module/checkout")]
        owners = {}
        for module in modules:
            source = module / "src/main/java"
            self.assertTrue((source / "module-info.java").is_file(), str(module))
            for java in source.rglob("*.java"):
                match = re.search(r"^package\s+([\w.]+);", java.read_text(), re.MULTILINE)
                if match:
                    package = match.group(1)
                    self.assertIn(owners.setdefault(package, module), (module,), package)
        boot = (ROOT / "fixtures/spring-boot-positive/src/main/java/module-info.java").read_text()
        self.assertNotIn("open module", boot)
        self.assertIn("opens dev.praml.boot to spring.beans;", boot)


if __name__ == "__main__":
    unittest.main()
