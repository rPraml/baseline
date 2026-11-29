#!/usr/bin/env python3
"""Make and check a signed Central bundle locally. Never uploads."""

import argparse
import hashlib
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
MODULES = ('baseline-checkstyle', 'baseline-parent', 'baseline-spring-boot-parent')
NS = {'m': 'http://maven.apache.org/POM/4.0.0'}


def check(condition, message):
    if not condition:
        raise SystemExit(message)


def validate(bundle, fingerprint, work):
    expected = set()
    coords = set()
    with ZipFile(bundle) as archive:
        for module in MODULES:
            pom = ROOT / module / 'pom.xml'
            model = ET.parse(pom).getroot()
            for field in ('name', 'description', 'url', 'licenses/m:license/m:name', 'licenses/m:license/m:url',
                          'developers/m:developer/m:name', 'scm/m:connection', 'scm/m:developerConnection', 'scm/m:url'):
                check(model.findtext(f'm:{field}', namespaces=NS), f'{module}: missing {field}')
            group, artifact, version = (model.findtext(f'm:{field}', namespaces=NS)
                                        for field in ('groupId', 'artifactId', 'version'))
            check(group == 'dev.praml' and artifact == module and re.fullmatch(r'\d+\.\d+\.\d+', version or ''),
                  f'{module}: invalid release coordinates')
            coords.add((group, artifact, version))
            suffixes = ('.pom', '.jar', '-sources.jar', '-javadoc.jar') if module == 'baseline-checkstyle' else ('.pom',)
            for suffix in suffixes:
                path = f'dev/praml/{module}/{version}/{module}-{version}{suffix}'
                data = archive.read(path)
                if suffix == '.pom':
                    check(data == pom.read_bytes(), f'{path}: consumer POM changed')
                for algorithm in ('md5', 'sha1', 'sha256', 'sha512'):
                    digest_path = f'{path}.{algorithm}'
                    check(archive.read(digest_path).decode().strip() == hashlib.new(algorithm, data).hexdigest(),
                          f'{path}: incorrect {algorithm} checksum')
                    expected.add(digest_path)
                payload = work / 'payload'
                signature = work / 'payload.asc'
                payload.write_bytes(data)
                signature.write_bytes(archive.read(f'{path}.asc'))
                status = subprocess.check_output(['gpg', '--batch', '--status-fd=1', '--verify', signature, payload],
                                                 text=True)
                check(any(line.split()[-1] == fingerprint for line in status.splitlines()
                          if line.startswith('[GNUPG:] VALIDSIG ')), f'{path}: unexpected signer')
                expected.update((path, f'{path}.asc'))
        check(sorted(archive.namelist()) == sorted(expected), 'Unexpected bundle entries')
    return coords


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='new output directory (must not exist)')
    parser.add_argument('fingerprint', help='primary GPG key fingerprint')
    args = parser.parse_args()
    fingerprint = args.fingerprint.upper()
    check(re.fullmatch(r'[A-F0-9]{40}', fingerprint), 'Expected a full GPG fingerprint')
    output = args.output.resolve()
    output.mkdir(mode=0o700)
    common = ['mvn', '-B', '-ntp', '-pl']
    modules = ','.join(MODULES)
    subprocess.run([*common, modules, 'clean', 'verify', 'org.apache.maven.plugins:maven-gpg-plugin:3.2.8:sign',
                    'org.sonatype.central:central-publishing-maven-plugin:0.12.0:publish', '-DskipUpload=true',
                    '-DautoPublish=false', '-DignorePublishedComponents=false', '-Dchecksums=all',
                    '-Dgpg.bestPractices=true', f'-Dgpg.keyname={fingerprint}', f'-DoutputDirectory={output}',
                    f'-DstagingDirectory={output / "staging"}'], cwd=ROOT, check=True)
    bundle = output / 'central-bundle.zip'
    coords = validate(bundle, fingerprint, output / 'staging')

    subprocess.run([*common, f'.,{modules}', 'org.cyclonedx:cyclonedx-maven-plugin:2.9.3:makeAggregateBom',
                    '-Dcyclonedx.skipAttach=true', '-DoutputFormat=json', '-DoutputName=baseline-release',
                    '-DoutputReactorProjects=false', f'-DoutputDirectory={output}'], cwd=ROOT, check=True)
    bom = json.loads((output / 'baseline-release.json').read_text())
    version = bom['metadata']['component']['version']
    check(bom['bomFormat'] == 'CycloneDX' and {c['version'] for c in bom['components']} == {version}
          and {(c['group'], c['name'], c['version']) for c in bom['components']} == coords,
          'Release SBOM does not describe the three current release modules at the release version')
    print(f'Verified signatures, POMs, checksums and release SBOM in {output}; no upload performed.')


if __name__ == '__main__':
    main()
