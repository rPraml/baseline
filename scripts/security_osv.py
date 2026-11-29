#!/usr/bin/env python3
"""Conservative OSV SBOM diagnostic; not a complete Baseline security gate."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

# OSV-Scanner 2.7.1 official Linux amd64 binary, GitHub release digest.
OSV_SHA256 = 'fb7dab19a8bd9bbe5c3189f09d4b7ee1820c9553a23bac202648a56efd2f6ee8'


def validate_bom(path):
    bom = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(bom, dict) or bom.get('bomFormat') != 'CycloneDX':
        raise ValueError('not a CycloneDX BOM')
    components = bom.get('components')
    if not isinstance(components, list) or not components:
        raise ValueError('missing or empty components: inventory not established')
    for component in components:
        if not isinstance(component, dict) or not isinstance(component.get('purl'), str):
            raise ValueError('component without package URL')
        purl = component['purl']
        if not purl.startswith('pkg:maven/') or '@' not in purl or not purl.split('@', 1)[1].split('?', 1)[0]:
            raise ValueError('component without versioned Maven package URL')
    return len(components)


def run(bom, scanner):
    count = validate_bom(bom)
    if hashlib.sha256(scanner.read_bytes()).hexdigest() != OSV_SHA256:
        raise ValueError('OSV binary digest mismatch')
    # Isolate the input from repository-local osv-scanner.toml ignore rules. Do not
    # accept caller-provided ignore files, thresholds, offline mode or extra flags.
    with tempfile.TemporaryDirectory(prefix='baseline-osv-') as directory:
        work = Path(directory)
        shutil.copyfile(bom, work / 'bom.cdx.json')
        (work / 'config.toml').write_text('', encoding='utf-8')
        result = subprocess.run([str(scanner.resolve()), 'scan', 'source', '--sbom',
                                 str(work / 'bom.cdx.json'), '--config', str(work / 'config.toml'),
                                 '--all-vulns', '--format', 'json', '--output-file', str(work / 'report.json')],
                                cwd=work, check=False, timeout=300)
        if result.returncode not in (0, 1):
            raise ValueError(f'OSV scanner error (exit {result.returncode})')
        report = json.loads((work / 'report.json').read_text(encoding='utf-8'))
        if not isinstance(report, dict) or not isinstance(report.get('results'), list):
            raise ValueError('invalid OSV report')
        if result.returncode == 1 or report['results']:
            print('FAIL OSV reported findings; review all findings, including unscored.', flush=True)
            return 1
    print(f'OSV reported no findings for {count} listed components; inventory completeness is not proven.')
    print('ERROR security clearance unresolved: CVSS source/version, unscored findings and license policy require owner resolution.')
    return 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sbom', required=True, type=Path)
    parser.add_argument('--scanner', required=True, type=Path)
    args = parser.parse_args()
    try:
        return run(args.sbom.resolve(), args.scanner.resolve())
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f'ERROR security scan: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
