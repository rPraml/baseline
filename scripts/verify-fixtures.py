#!/usr/bin/env python3
"""Compatibility tests for parents already installed by mvn clean install."""

import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from java_fixture_versions import boot_version

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / 'fixtures'
CASES = {
    'rawtypes': 'found raw type',
    'deprecated': 'has been deprecated',
    'error-prone': '[ReferenceEquality]',
    'nullaway': '[NullAway]',
    'checkstyle': '[AvoidStarImport]',
    'processor': 'Intentional broken processor fixture',
    'coverage': 'Coverage checks have not been met',
}


def verify(project, args=(), failure=None, markers=()):
    result = subprocess.run(['mvn', '-B', '-ntp', '-f', str(project / 'pom.xml'), *args],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=180)
    if result.returncode != (1 if failure else 0) or any(
        marker not in result.stdout for marker in ((*markers, failure) if failure else markers)
    ):
        raise SystemExit(f'{project.name}: unexpected result ({result.returncode}):\n{result.stdout}')
    print(f'{project.name}: {failure or "verified"}', flush=True)


def copy_fixture(source, dest):
    return shutil.copytree(source, dest, ignore=shutil.ignore_patterns('target', 'cases'))


def main():
    with tempfile.TemporaryDirectory(prefix='baseline-fixtures-') as directory:
        work = Path(directory)
        for name in ('generic-positive', 'spring-boot-positive'):
            project = copy_fixture(FIXTURES / name, work / name)
            # These builds must resolve repository POMs, not checkout parents.
            pom = project / 'pom.xml'
            pom.write_text(re.sub(r'<relativePath>[^<]+</relativePath>', '<relativePath/>', pom.read_text()))
            markers = ['All coverage checks have been met.']
            if name == 'spring-boot-positive':
                markers.append(f'spring-boot:{boot_version()}:repackage')
            verify(project, ['verify'], markers=markers)

        fixture = FIXTURES / 'negative'
        for name, marker in CASES.items():
            project = copy_fixture(fixture, work / name)
            source = project / 'src/main/java/dev/praml/negative'
            source.mkdir(parents=True, exist_ok=True)
            cases = fixture / 'cases'
            shutil.copyfile(cases / f'{name}.java.txt', source / ('CoverageTarget.java' if name == 'coverage' else 'Broken.java'))
            if name == 'deprecated':
                shutil.copyfile(cases / 'deprecated-client.java.txt', source / 'DeprecatedClient.java')
            if name == 'coverage':
                tests = project / 'src/test/java/dev/praml/negative'
                tests.mkdir(parents=True)
                shutil.copyfile(cases / 'coverage-test.java.txt', tests / 'CoverageTargetTest.java')
                verify(project, ['verify'], failure=marker, markers=(
                    'lines covered ratio is 0.75, but expected minimum is 0.80',
                    'branches covered ratio is 0.50, but expected minimum is 0.70',
                ))
                verify(project, ['-Djacoco.line.minimum=0.75', '-Djacoco.branch.minimum=0.50', 'clean', 'verify'],
                       markers=('All coverage checks have been met.',))
            else:
                profile = ['-Pbroken-processor'] if name == 'processor' else []
                verify(project, [*profile, 'compile'], failure=marker)

        multi = copy_fixture(FIXTURES / 'multi-module', work / 'multi-module')
        verify(multi, ['verify'])
        for module in ('catalog', 'checkout'):
            if not (multi / module / 'target/site/jacoco/jacoco.xml').is_file():
                raise SystemExit(f'No coverage report in {module}')
        verify(multi, ['-Pno-tests', 'clean', 'verify'], failure='project no-tests: No tests to run!')


if __name__ == '__main__':
    main()
