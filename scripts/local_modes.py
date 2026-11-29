#!/usr/bin/env python3
"""Partial local Maven entrypoints, not Baseline gate certification.

Example: python3 scripts/local_modes.py fast --project /path/to/project --maven /path/to/mvn
Maven executes project-controlled code and can write build outputs and its local cache.
Use only a project and Maven installation you trust and are authorized to build.
"""
import argparse
from pathlib import Path
import subprocess
import sys
import time


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('fast', 'verify', 'deep'))
    parser.add_argument('--project', required=True, type=Path, help='authorized Maven project directory')
    parser.add_argument('--maven', required=True, type=Path, help='Maven executable (not a shell command)')
    parser.add_argument('--timeout', type=int, default=600, help='Maven timeout in seconds (1..3600)')
    args = parser.parse_args(argv)
    if not 1 <= args.timeout <= 3600:
        parser.error('timeout must be between 1 and 3600 seconds')
    project = args.project.resolve()
    maven = args.maven.resolve()
    if not project.is_dir() or not (project / 'pom.xml').is_file():
        print('ERROR project: directory with pom.xml required')
        return 2
    if not maven.is_file():
        print('ERROR Maven: executable not found')
        return 2
    if args.mode == 'fast':
        goals = ['test']
    elif args.mode == 'verify':
        goals = ['clean', 'verify']
    else:
        goals = ['-Pbaseline-pitest', 'clean', 'verify']
    print(f'Mode: {args.mode}; partial local Maven execution, not full Baseline Verify', flush=True)
    start = time.monotonic()
    try:
        result = subprocess.run([str(maven), '-B', '-f', str(project / 'pom.xml'), *goals],
                                cwd=project, timeout=args.timeout, check=False)
        status = 'PASS' if result.returncode == 0 else 'FAIL'
        print(f'{status} Maven lifecycle ({" ".join(goals)}), exit {result.returncode}')
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f'ERROR Maven lifecycle: {exc}')
        status = 'ERROR'
    print(f'Elapsed: {time.monotonic() - start:.2f}s')
    print('OFF optional SonarQube/formatter execution: not run by this Maven-only entrypoint')
    if args.mode != 'fast':
        print('INCOMPLETE full Verify: this Maven-only entrypoint does not collect trusted test/report, '
              'changed/security-critical coverage, security or license evidence; use the required CI workflow')
        print('REQUIRED CI evidence is distinct from release prerequisites #11/#12 and human release approval')
        if args.mode == 'deep':
            print('ERROR PIT execution not independently verified; inspect its report and run Deep against an '
                  'applicable Java module with mutation targets')
            print('ERROR native and other release checks not run; determine applicability separately')
        return 1 if status != 'ERROR' else 2
    print('N/A required PR and extended gates: Fast is iteration feedback only')
    return {'PASS': 0, 'FAIL': 1, 'ERROR': 2}[status]


if __name__ == '__main__':
    sys.exit(main())
