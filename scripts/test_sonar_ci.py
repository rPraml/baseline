import subprocess
from unittest import TestCase
from unittest.mock import Mock

from sonar_ci import run


class SonarTest(TestCase):
    def check(self, mode, call, host='https://sonar.example.invalid', token='synthetic'):
        return run(mode, host, 'fixture', token, call)

    def test_off_and_bad_mode_never_run(self):
        execute = Mock()
        self.assertEqual(self.check('off', execute), ('OFF — analysis not run', 0))
        self.assertEqual(self.check('incorrect', execute)[1], 2)
        execute.assert_not_called()

    def test_pass_waits_for_confirmed_quality_gate_and_keeps_build_unauthenticated(self):
        execute = Mock(side_effect=[(0, ''), (0, 'QUALITY GATE STATUS: PASSED')])
        self.assertEqual(self.check('required', execute), ('PASS — quality gate passed', 0))
        self.assertEqual(execute.call_args_list[0].args, (['clean', 'verify'], False))
        self.assertTrue(execute.call_args_list[1].args[1])
        self.assertIn('-Dsonar.qualitygate.wait=true', execute.call_args_list[1].args[0])

    def test_findings_vs_outage(self):
        for mode, label, code in (('advisory', 'ADVISORY FAIL', 0), ('required', 'FAIL', 1)):
            result = self.check(mode, Mock(side_effect=[(0, ''), (1, 'QUALITY GATE STATUS: FAILED')]))
            self.assertTrue(result[0].startswith(label))
            self.assertEqual(result[1], code)
        for mode, label, code in (('advisory', 'ADVISORY ERROR', 0), ('required', 'ERROR', 2)):
            result = self.check(mode, Mock(side_effect=[(0, ''), subprocess.TimeoutExpired('sonar', 1)]))
            self.assertTrue(result[0].startswith(label))
            self.assertEqual(result[1], code)

    def test_missing_configuration_and_unknown_result_are_not_pass(self):
        execute = Mock()
        self.assertEqual(self.check('required', execute, token='')[1], 2)
        execute.assert_not_called()
        self.assertEqual(self.check('required', Mock(side_effect=[(0, ''), (0, '')]))[1], 2)
