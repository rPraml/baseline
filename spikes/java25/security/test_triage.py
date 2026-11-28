import json
from pathlib import Path
import tempfile
import unittest

from triage import classify, delta, inventory


TARGET = {"Class": "lang-pkgs", "Type": "jar"}
VULN = {"VulnerabilityID": "TEST-1", "PkgName": "example", "InstalledVersion": "1.0"}


class TriageTest(unittest.TestCase):
    def test_threshold_disagreement_and_fix_hint(self):
        row = classify(TARGET, {**VULN, "CVSS": {"a": {"V2Score": 5.0}, "b": {"V40Score": 7.0}},
                                "Severity": "LOW", "Status": "fixed", "FixedVersion": "2.0"})
        self.assertEqual(row["band"], "at-or-above-7")
        self.assertTrue(row["threshold_disagreement"])
        self.assertEqual(row["fix_hint"], "2.0")

    def test_vector_and_label_do_not_supply_a_score(self):
        row = classify(TARGET, {**VULN, "Severity": "HIGH", "CVSS": {"a": {"V3Vector": "vector"}}})
        self.assertEqual(row["band"], "unscored")
        self.assertIsNone(row["max_cvss"])

    def test_zero_is_scored(self):
        row = classify(TARGET, {**VULN, "CVSS": {"a": {"V3Score": 0}}})
        self.assertEqual(row["band"], "below-7")

    def test_invalid_scores_do_not_silently_clear(self):
        for value in (-1, 11, "7", True, float("nan")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                classify(TARGET, {**VULN, "CVSS": {"a": {"V3Score": value}}})

    def test_empty_and_missing_targets(self):
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "report.json"
            data = {"SchemaVersion": 2, "ArtifactType": "filesystem"}
            for results in ([], [TARGET], [{**TARGET, "Packages": []}]):
                report.write_text(json.dumps({**data, "Results": results}))
                with self.assertRaisesRegex(ValueError, "incomplete inventory"):
                    inventory(report)
            report.write_text(json.dumps({**data, "Results": [{**TARGET, "Packages": [{"Name": "example"}]}]}))
            with self.assertRaisesRegex(ValueError, "node-pkg"):
                inventory(report, ["jar", "node-pkg"])
            self.assertEqual(inventory(report, ["jar"])[0]["totals"]["rows"], 0)

    def test_delta_preserves_multiplicity_and_triage_changes(self):
        old = classify(TARGET, VULN)
        new = classify(TARGET, {**VULN, "CVSS": {"a": {"V3Score": 7.1}}})
        replacement = classify(TARGET, {**VULN, "InstalledVersion": "2.0"})
        diff = delta([old, old], [new, replacement])
        self.assertEqual(diff["no_longer_observed"][0]["rows"], 1)
        self.assertEqual(diff["newly_observed"][0]["version"], "2.0")
        self.assertEqual(diff["retained_with_changed_triage_data"][0]["current"][0]["band"], "at-or-above-7")
