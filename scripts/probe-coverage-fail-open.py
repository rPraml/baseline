#!/usr/bin/env python3
"""Diagnostic negative controls; success of this probe is NOT a coverage gate."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--maven', type=Path, required=True)
    parser.add_argument('--java-home', type=Path, required=True)
    parser.add_argument('--repository', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='baseline-coverage-controls-') as tmp:
        project = Path(tmp) / 'consumer'
        shutil.copytree(ROOT / 'fixtures/generic-positive', project, ignore=shutil.ignore_patterns('target'))
        settings = Path(tmp) / 'settings.xml'
        settings.write_text('<settings/>\n', encoding='utf-8')
        env = {'JAVA_HOME': str(args.java_home.resolve()), 'PATH': str(args.java_home.resolve() / 'bin') + ':/usr/bin:/bin',
               'HOME': str(Path.home()), 'LC_ALL': 'C.UTF-8'}
        common = [str(args.maven.resolve()), '-o', '-B', '-ntp', '--settings', str(settings),
                  f'-Dmaven.repo.local={args.repository.resolve()}', '-f', str(project / 'pom.xml')]

        def mvn(*goals):
            return subprocess.run(common + list(goals), env=env, text=True, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, timeout=180)

        baseline = mvn('clean', 'verify')
        if baseline.returncode:
            raise RuntimeError('Positive prerequisite failed:\n' + baseline.stdout[-5000:])
        data = project / 'target/jacoco.exec'
        valid = data.read_bytes()
        if not valid:
            raise RuntimeError('Positive fixture produced no execution data')
        cases = {'missing': None, 'empty': b'', 'invalid': b'not a jacoco execution file', 'stale': valid}
        for label, content in cases.items():
            if data.exists():
                data.unlink()
            if content is not None:
                data.write_bytes(content)
            result = mvn('-DskipTests', 'verify')
            errors = [line for line in result.stdout.splitlines() if '[ERROR]' in line]
            print(f'{label}: exit={result.returncode}; tests deliberately skipped; '
                  f'coverage skip={"Skipping JaCoCo execution" in result.stdout}; '
                  f'coverage pass={"All coverage checks have been met" in result.stdout}; '
                  f'error={next((line for line in errors if "Failed to execute" in line), errors[0] if errors else "none")}')
        result = mvn('clean', 'verify', '-DargLine=-Xmx512m')
        print(f'argLine override: exit={result.returncode}; '
              f'coverage skip={"Skipping JaCoCo execution" in result.stdout}; '
              f'coverage pass={"All coverage checks have been met" in result.stdout}')
        print('Diagnostic observations only: any build success with absent/stale data or skipped tests is a blocker.')


if __name__ == '__main__':
    main()
