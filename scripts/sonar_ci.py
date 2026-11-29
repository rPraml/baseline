#!/usr/bin/env python3
"""Run main-branch SonarQube analysis and report its policy outcome."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlsplit

GOAL = 'org.sonarsource.scanner.maven:sonar-maven-plugin:5.9.0.7382:sonar'


def run(mode, host, project, token, execute):
    if mode == 'off':
        return 'OFF — analysis not run', 0
    if mode not in ('advisory', 'required'):
        return 'ERROR — invalid owner-selected Sonar mode', 2

    def failure(label, reason, code):
        if mode == 'advisory':
            return f'ADVISORY {label} — {reason}', 0
        return f'{label} — {reason}', code

    address = urlsplit(host)
    if address.scheme != 'https' or not address.hostname or address.username or not project or not token:
        return failure('ERROR', 'HTTPS endpoint, project key or token not configured', 2)
    try:
        built, _ = execute(['clean', 'verify'], False)
        if built:
            return failure('ERROR', 'Maven preparation failed; analysis unavailable', 2)
        result, output = execute([GOAL, f'-Dsonar.projectKey={project}', '-Dsonar.qualitygate.wait=true',
                                  '-Dsonar.qualitygate.timeout=180'], True)
    except (OSError, subprocess.SubprocessError):
        return failure('ERROR', 'scanner could not run or timed out', 2)
    upper = output.upper()
    if re.search(r'QUALITY GATE STATUS:\s*FAILED\b', upper):
        return failure('FAIL', 'quality gate reported findings', 1)
    if result or not re.search(r'QUALITY GATE STATUS:\s*PASSED\b', upper):
        return failure('ERROR', 'scanner/service error or no confirmed quality gate result', 2)
    return f'{"ADVISORY " if mode == "advisory" else ""}PASS — quality gate passed', 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--maven', required=True, type=Path)
    parser.add_argument('--repo', required=True, type=Path)
    args = parser.parse_args()
    env = os.environ.copy()
    token = env.pop('SONAR_TOKEN', '')
    host = env.pop('SONAR_HOST_URL', '')

    def execute(goals, authenticated):
        credentials = {'SONAR_TOKEN': token, 'SONAR_HOST_URL': host} if authenticated else {}
        completed = subprocess.run([str(args.maven), '-B', '-ntp', *goals], cwd=args.repo,
                                   env=env | credentials, capture_output=True, text=True, timeout=600)
        output = completed.stdout + completed.stderr
        safe = output.replace(token, '[redacted]') if token else output
        print(safe[-30_000:].replace('::', ': :'), end='')
        return completed.returncode, output

    try:
        status, code = run(env.get('BASELINE_SONAR_MODE') or 'advisory', host,
                           env.get('BASELINE_SONAR_PROJECT_KEY', ''), token, execute)
    except ValueError:
        status, code = 'ERROR — invalid Sonar configuration', 2
    print(status)
    if summary := env.get('GITHUB_STEP_SUMMARY'):
        with Path(summary).open('a', encoding='utf-8') as fd:
            fd.write(f'### SonarQube: {status}\n')
    return code


if __name__ == '__main__':
    sys.exit(main())
