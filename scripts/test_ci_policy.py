"""Guard the owner-approved CI scope without executing optional external tools."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class CiPolicyTests(unittest.TestCase):
    def test_required_workflows_do_not_execute_uncleared_formatter_or_artificial_blocker(self):
        for name in ("pr-validation.yml", "maven-candidate.yml", "nightly-candidate.yml"):
            text = (ROOT / ".github/workflows" / name).read_text().lower()
            with self.subTest(workflow=name):
                self.assertNotIn("qodana", text)
                self.assertNotIn("scripts/format.py", text)
                self.assertNotIn("clearance:", text)
        pr = (ROOT / ".github/workflows/pr-validation.yml").read_text()
        self.assertNotIn("--mode named", pr)
        self.assertIn("--mode classpath", pr)
        self.assertIn("deep: true", pr)

    def test_optional_sonar_defaults_off_and_required_mode_is_not_continue_on_error(self):
        text = (ROOT / ".github/workflows/sonar.yml").read_text()
        self.assertIn("vars.BASELINE_SONAR_MODE || 'off'", text)
        self.assertIn("continue-on-error: ${{ vars.BASELINE_SONAR_MODE == 'advisory' }}", text)


if __name__ == "__main__":
    unittest.main()
