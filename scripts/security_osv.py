#!/usr/bin/env python3
"""Scan a verified Maven SBOM and enforce the Baseline CVSS policy."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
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


def supported_vectors(records):
    if not isinstance(records, list):
        raise ValueError('invalid OSV severity list')
    for entry in records:
        if not isinstance(entry, dict) or not isinstance(entry.get('type'), str) or not isinstance(entry.get('score'), str):
            raise ValueError('invalid OSV severity record')
        kind, score = entry['type'], entry['score']
        if kind == 'CVSS_V3' and score.startswith('CVSS:3.0/'):
            continue
        prefix = {'CVSS_V3': 'CVSS:3.1/', 'CVSS_V4': 'CVSS:4.0/'}.get(kind)
        if prefix:
            if not score.startswith(prefix):
                raise ValueError('invalid CVSS version for OSV severity record')
            yield score


def attributable(vulnerability, package):
    vectors = set(supported_vectors(vulnerability.get('severity', [])))
    affected = vulnerability.get('affected', [])
    if not isinstance(affected, list) or not all(isinstance(row, dict) and isinstance(row.get('package', {}), dict)
                                                 for row in affected):
        raise ValueError('invalid OSV affected records')
    matches = [row for row in affected if row.get('package', {}).get('name') == package['name']
               and row['package'].get('ecosystem') == 'Maven']
    uncertain = set()
    for row in matches:
        scores = set(supported_vectors(row.get('severity', [])))
        # The scanner matched this package/version. Package scores are attributable
        # if there is one matching affected record, or this record lists the version.
        versions = row.get('versions', [])
        if not isinstance(versions, list) or not all(isinstance(v, str) for v in versions):
            raise ValueError('invalid OSV affected versions')
        if len(matches) == 1 or package['version'] in versions:
            vectors.update(scores)
        else:
            uncertain.update(scores)
    return vectors, uncertain


def findings(report):
    if not isinstance(report, dict) or not isinstance(report.get('results'), list):
        raise ValueError('invalid OSV report')
    for result in report['results']:
        if not isinstance(result, dict) or not isinstance(result.get('packages'), list) or not result['packages']:
            raise ValueError('invalid OSV result')
        for match in result['packages']:
            if not isinstance(match, dict):
                raise ValueError('invalid OSV package result')
            package, vulnerabilities, groups = (match.get(k) for k in ('package', 'vulnerabilities', 'groups'))
            if (not isinstance(package, dict) or package.get('ecosystem') != 'Maven'
                    or not all(isinstance(package.get(k), str) and package[k] for k in ('name', 'version'))
                    or not isinstance(vulnerabilities, list) or not vulnerabilities
                    or not isinstance(groups, list) or not groups):
                raise ValueError('invalid OSV package or advisory groups')
            by_id = {}
            for vulnerability in vulnerabilities:
                advisory = vulnerability.get('id') if isinstance(vulnerability, dict) else None
                if (not isinstance(advisory, str) or not re.fullmatch(r'[A-Za-z0-9_.-]+', advisory)
                        or advisory in by_id):
                    raise ValueError('invalid or duplicate OSV advisory ID')
                by_id[advisory] = attributable(vulnerability, package)
            for group in groups:
                ids = group.get('ids') if isinstance(group, dict) else None
                if (not isinstance(ids, list) or not ids or not all(isinstance(x, str) and x in by_id for x in ids)
                        or len(set(ids)) != len(ids)):
                    raise ValueError('invalid or overlapping OSV advisory group')
                scores, uncertain = set(), set()
                for advisory in ids:
                    a, b = by_id.pop(advisory)
                    scores.update(a)
                    uncertain.update(b)
                yield (f'{package["name"]}@{package["version"]}', sorted(ids), scores, uncertain - scores)
            if by_id:
                raise ValueError('OSV advisories missing from groups')


def score_vectors(vectors):
    calculator = Path(os.environ.get('BASELINE_CVSS_MODULE', ''))
    if not calculator.is_absolute() or not calculator.is_file():
        raise ValueError('pinned CVSS calculator missing (BASELINE_CVSS_MODULE)')
    result = subprocess.run(['node', str(Path(__file__).with_name('cvss-base.cjs')), str(calculator)],
                            input=json.dumps(vectors), text=True, capture_output=True, check=False, timeout=30)
    if result.returncode:
        raise ValueError('CVSS vector validation or calculator execution failed')
    scores = json.loads(result.stdout)
    if (not isinstance(scores, list) or len(scores) != len(vectors)
            or any(type(n) not in (int, float) or not 0 <= n <= 10 for n in scores)):
        raise ValueError('invalid CVSS base score output')
    return dict(zip(vectors, scores))


def evaluate(report, exit_code):
    groups = list(findings(report))
    if exit_code == 1 and not groups:
        raise ValueError('OSV returned findings without evidence')
    vectors = sorted({v for _, _, attributable_scores, _ in groups for v in attributable_scores})
    computed = score_vectors(vectors) if vectors else {}
    blocked = False
    for package, ids, attributable_scores, uncertain in groups:
        score = max((computed[v] for v in attributable_scores), default=None)
        if score is None or uncertain:
            status = 'FAIL'
            reason = 'unscored or ambiguous version-specific score; documented manual assessment required'
        else:
            status = 'FAIL' if score >= 7 else 'WARNING' if score >= 4 else 'INFO'
            reason = f'highest attributable CVSS base score {score:.1f}'
        print(f'{status} OSV {package!r} {", ".join(ids)}: {reason}')
        blocked |= status == 'FAIL'
    return int(blocked), len(groups)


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
        status, groups = evaluate(report, result.returncode)
    if not status:
        print(f'PASS OSV: {groups} non-blocking findings across {count} listed components '
              '(not license or release clearance).')
    return status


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
