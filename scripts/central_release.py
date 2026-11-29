#!/usr/bin/env python3
"""Build, sign and preflight the Baseline 0.1.0 bundle; no network upload code."""
import argparse
from hashlib import new, sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.request import urlopen
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
GROUP, VERSION = 'dev.praml', '0.1.0'
ARTIFACTS = ('baseline-parent', 'baseline-spring-boot-parent', 'baseline-checkstyle')
BASE = 'dev/praml'
PAYLOAD = {
    f'{BASE}/{artifact}/{VERSION}/{artifact}-{VERSION}{suffix}': (artifact, suffix)
    for artifact in ARTIFACTS
    for suffix in (('.pom', '.jar', '-sources.jar', '-javadoc.jar') if artifact == ARTIFACTS[2] else ('.pom',))
}
SBOMS = {f'sbom/{artifact}.cdx.json' for artifact in ARTIFACTS}
NS = {'': 'http://maven.apache.org/POM/4.0.0'}
CHECKSUMS = ('md5', 'sha1', 'sha256', 'sha512')
MANIFEST = 'manifest.json'
BUNDLE = 'central-bundle.zip'
CENTRAL = 'https://repo.maven.apache.org/maven2'


def need(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data, algorithm='sha256'):
    return new(algorithm, data, usedforsecurity=algorithm not in ('md5', 'sha1')).hexdigest()


def verify_payload(path, data):
    artifact, suffix = PAYLOAD[path]
    if suffix != '.pom':
        with ZipFile(data) as jar:
            need(jar.testzip() is None, f'{path}: corrupt JAR')
            if suffix == '-javadoc.jar':
                need(b'no Java API' in jar.read('README.md'), f'{path}: missing resource documentation')
            else:
                ET.fromstring(jar.read('baseline-checkstyle.xml'))
                need(b'Apache License' in jar.read('META-INF/LICENSE'), f'{path}: missing Apache license')
                need(not any(name.endswith('.class') for name in jar.namelist()), f'{path}: not resource-only')
        return
    pom = ET.parse(data).getroot()

    def value(name):
        return (pom.findtext(name, namespaces=NS) or '').strip()

    packaging = 'jar' if artifact == ARTIFACTS[2] else 'pom'
    # Maven's consumer writer omits the default jar packaging.
    actual_packaging = value('packaging') if pom.find('packaging', NS) is not None else 'jar'
    need(actual_packaging == packaging, f'{path}: expected packaging={packaging}')
    fields = {'modelVersion': '4.0.0', 'groupId': GROUP, 'artifactId': artifact, 'version': VERSION,
              'licenses/license/name': 'Apache-2.0'}
    for field, expected in fields.items():
        need(value(field) == expected, f'{path}: expected {field}={expected}')
    for field in ('name', 'description', 'url', 'licenses/license/url', 'developers/developer/name',
                  'scm/connection', 'scm/developerConnection', 'scm/url'):
        need(value(field), f'{path}: missing {field}')
    for tag in ('repositories', 'pluginRepositories', 'distributionManagement'):
        need(not pom.findall(f'.//{tag}', NS), f'{path}: unexpected {tag}')
    # Check declarations in the consumer POM itself, without resolving BOMs or inheritance.
    managed_path = 'dependencyManagement/dependencies/dependency'
    for location in (managed_path, f'profiles/profile/{managed_path}'):
        for dependency in pom.findall(location, NS):
            coordinate = ':'.join((dependency.findtext(field, namespaces=NS) or '').strip()
                                  for field in ('groupId', 'artifactId'))
            need((dependency.findtext('version', namespaces=NS) or '').strip(),
                 f'{path}: missing dependency management version for {coordinate}')
    if artifact == ARTIFACTS[0]:
        need(value('properties/baseline.version') == VERSION, 'Checkstyle version differs from release')
    if artifact == ARTIFACTS[1]:
        need(tuple(value(f'parent/{field}') for field in ('groupId', 'artifactId', 'version')) ==
             (GROUP, ARTIFACTS[0], VERSION), 'Boot parent does not resolve the released generic parent')
        need(pom.find('parent/relativePath', NS) is None, 'Boot consumer POM contains a checkout relativePath')
        plugins = pom.findall('build/pluginManagement/plugins/plugin', NS)
        need(any(p.findtext('artifactId', namespaces=NS) == 'spring-boot-maven-plugin' and
                 p.findtext('version', namespaces=NS) == '${spring-boot.version}' for p in plugins),
             'Boot plugin version must remain consumer-selected')
        need(pom.find('dependencyManagement', NS) is None, 'Boot parent must not select a BOM')


def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def git(*args):
    return run('git', '-C', ROOT, *args, capture_output=True, text=True).stdout.strip()


def check_commit(commit):
    need(re.fullmatch(r'[0-9a-f]{40}', commit), 'supply the full source commit SHA')


def maven(work, source, settings=''):
    # No caller Maven startup hooks or private settings; use a new local repository for each phase.
    work.mkdir()
    config = work / 'settings.xml'
    config.write_text('<settings><mirrors><mirror><id>public-central</id>'
                      f'<url>{CENTRAL}</url><mirrorOf>*,!release-staging</mirrorOf></mirror></mirrors>'
                      f'{settings}</settings>\n')
    empty = work / 'empty.xml'
    empty.write_text('<settings/>\n')
    env = {k: os.environ[k] for k in ('HOME', 'PATH', 'JAVA_HOME') if k in os.environ}
    env.update(MAVEN_SKIP_RC='true', LC_ALL='C.UTF-8', TZ='UTC')

    def invoke(cwd, *args):
        run(source / 'mvnw', '-B', '-ntp', '-C', '-s', config, '-gs', empty,
            f'-Dmaven.repo.local={work / "m2"}', *args, cwd=cwd, env=env)

    return invoke


def consumers(work, source, repository=None):
    settings = ''
    if repository is not None:
        remote = f'<id>release-staging</id><url>{repository.as_uri()}</url>'
        settings = (f'<profiles><profile><id>staging</id><repositories><repository>{remote}</repository>'
                    f'</repositories><pluginRepositories><pluginRepository>{remote}</pluginRepository>'
                    '</pluginRepositories></profile></profiles><activeProfiles><activeProfile>staging</activeProfile>'
                    '</activeProfiles>')
    invoke = maven(work, source, settings)
    for fixture in ('processor', 'generic-positive', 'spring-boot-positive'):
        copy = work / fixture
        shutil.copytree(source / 'fixtures' / fixture, copy, ignore=shutil.ignore_patterns('target'))
        invoke(copy, 'clean', 'install' if fixture == 'processor' else 'verify')
    if repository is not None:
        # Verify Maven actually fetched these exact bytes, not just some other installed copy of the parents.
        for path, (_, suffix) in PAYLOAD.items():
            if suffix in ('.pom', '.jar'):
                need((work / 'm2' / path).read_bytes() == (repository / path).read_bytes(),
                     f'consumer resolved different bytes: {path}')
    print('PASS: standalone Java and Boot consumers resolved both parents and Checkstyle')


def checksums(data):
    return {alg: digest(data, alg).encode('ascii') + b'\n' for alg in CHECKSUMS}


def build(commit, output):
    check_commit(commit)
    need(git('rev-parse', 'HEAD') == commit and not git('status', '--porcelain'), 'need a clean checkout at --commit')
    timestamp = git('show', '-s', '--format=%ct', commit)
    with tempfile.TemporaryDirectory(prefix='baseline-release-') as temporary:
        work = Path(temporary)
        source = work / 'src'
        source.mkdir()
        archive = work / 'source.tar'
        run('git', '-C', ROOT, 'archive', '-o', archive, commit)
        run('tar', '-xf', archive, '-C', source)
        invoke = maven(work / 'build', source)
        invoke(source, '-pl', ','.join(ARTIFACTS), f'-Dproject.build.outputTimestamp={timestamp}', 'clean', 'install',
               'org.cyclonedx:cyclonedx-maven-plugin:2.9.3:makeBom', '-DoutputFormat=json',
               '-DoutputName=release', '-DincludeBomSerialNumber=false')
        staging = work / 'repository'
        files = {}
        for path, (artifact, suffix) in PAYLOAD.items():
            deployed = work / 'build' / 'm2' / path
            if suffix != '.pom':
                need(deployed.read_bytes() == (source / artifact / 'target' / deployed.name).read_bytes(),
                     f'built and installed JAR differ: {path}')
            with deployed.open('rb') as file:
                verify_payload(path, file)
            files[path] = deployed.read_bytes()
            location = staging / path
            location.parent.mkdir(parents=True, exist_ok=True)
            location.write_bytes(files[path])
            for algorithm, checksum in checksums(files[path]).items():
                location.with_suffix(f'{location.suffix}.{algorithm}').write_bytes(checksum)
        for artifact in ARTIFACTS:
            bom = (source / artifact / 'target/release.json').read_bytes()
            parsed = json.loads(bom)
            component = parsed['metadata']['component']
            need(parsed['bomFormat'] == 'CycloneDX' and (component['group'], component['name'], component['version'])
                 == (GROUP, artifact, VERSION), f'wrong SBOM for {artifact}')
            files[f'sbom/{artifact}.cdx.json'] = bom
        consumers(work / 'consumer', source, staging)
    output.mkdir()
    for path, data in files.items():
        location = output / path
        location.parent.mkdir(parents=True, exist_ok=True)
        location.write_bytes(data)
    manifest = {'commit': commit, 'timestamp': int(timestamp), 'sha256': {p: digest(d) for p, d in files.items()}}
    (output / MANIFEST).write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n')
    print(f'PASS: verified unsigned release payload and SBOMs: {output / MANIFEST}')


def manifest_at(directory, commit):
    check_commit(commit)
    manifest = json.loads((directory / MANIFEST).read_text())
    need(manifest['commit'] == commit and set(manifest['sha256']) == set(PAYLOAD) | SBOMS,
         'manifest has wrong source commit or file set')
    return manifest['sha256']


def gpg(*args, **kwargs):
    return run('gpg', '--batch', '--no-tty', *args, **kwargs)


def fingerprint(value):
    need(re.fullmatch(r'[A-F0-9]{40}', value), 'supply the full uppercase OpenPGP primary key fingerprint')
    return value


def verify_bundle(bundle, hashes, signer):
    fingerprint(signer)
    expected = {p + suffix for p in PAYLOAD for suffix in ('', '.asc', *(f'.{a}' for a in CHECKSUMS))}
    with ZipFile(bundle) as zip_, tempfile.TemporaryDirectory(prefix='baseline-preflight-') as directory:
        names = zip_.namelist()
        need(len(names) == len(expected) and set(names) == expected, 'unexpected or duplicate ZIP entries')
        for path in PAYLOAD:
            data = zip_.read(path)
            need(digest(data) == hashes[path], f'payload digest differs from verified build: {path}')
            for algorithm, checksum in checksums(data).items():
                need(zip_.read(f'{path}.{algorithm}') == checksum, f'bad {algorithm} sidecar: {path}')
            artifact = Path(directory) / 'payload'
            artifact.write_bytes(data)
            with artifact.open('rb') as file:
                verify_payload(path, file)
            signature = Path(directory) / 'payload.asc'
            signature.write_bytes(zip_.read(f'{path}.asc'))
            need(signature.read_bytes().startswith(b'-----BEGIN PGP SIGNATURE-----'), f'not ASCII armor: {path}')
            result = gpg('--status-fd', '1', '--verify', signature, artifact, capture_output=True, text=True)
            need(any(line.split()[2] == signer for line in result.stdout.splitlines()
                     if line.startswith('[GNUPG:] VALIDSIG ')), f'unexpected signer: {path}')
    print(f'PASS: exact ZIP layout, POM/JAR content, build digests, checksums and OpenPGP signatures: {bundle}')


def sign(directory, commit, signer, output):
    hashes = manifest_at(directory, commit)
    fingerprint(signer)
    for path, expected in hashes.items():
        need(sha256((directory / path).read_bytes()).hexdigest() == expected, f'changed build output: {path}')
    need(not output.exists(), f'bundle already exists: {output}')
    with tempfile.TemporaryDirectory(prefix='baseline-sign-') as temporary:
        archive = Path(temporary) / BUNDLE
        with ZipFile(archive, 'x') as zip_:
            for path in sorted(PAYLOAD):
                artifact = directory / path
                signature = archive.with_suffix('.asc')
                argv = ['--armor', '--local-user', f'{signer}!', '--output', signature, '--detach-sign', artifact]
                passphrase = os.environ.get('GPG_PASSPHRASE')
                if passphrase is not None:
                    gpg('--pinentry-mode', 'loopback', '--passphrase-fd', '0', *argv,
                        input=passphrase + '\n', text=True)
                else:
                    gpg(*argv)
                data = artifact.read_bytes()
                zip_.writestr(ZipInfo(path), data)
                zip_.writestr(ZipInfo(path + '.asc'), signature.read_bytes())
                signature.unlink()
                for alg, checksum in checksums(data).items():
                    zip_.writestr(ZipInfo(f'{path}.{alg}'), checksum)
        verify_bundle(archive, hashes, signer)
        with output.open('xb') as file, archive.open('rb') as validated:
            shutil.copyfileobj(validated, file)
    print(f'SHA256 {digest(output.read_bytes())}  {output}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ('build', 'sign', 'validate', 'resolve-central'):
        cmd = sub.add_parser(name)
        cmd.add_argument('--commit', required=True)
        cmd.add_argument('--directory', required=True, type=lambda path: Path(path).resolve())
        if name in ('sign', 'validate'):
            cmd.add_argument('--fingerprint', required=True)
            cmd.add_argument('--bundle', required=True, type=lambda path: Path(path).resolve())
    args = parser.parse_args()
    try:
        if args.command == 'build':
            build(args.commit, args.directory)
        elif args.command == 'sign':
            sign(args.directory, args.commit, args.fingerprint, args.bundle)
        elif args.command == 'validate':
            verify_bundle(args.bundle, manifest_at(args.directory, args.commit), args.fingerprint)
        else:
            hashes = manifest_at(args.directory, args.commit)
            for path in PAYLOAD:
                with urlopen(f'{CENTRAL}/{path}', timeout=30) as response:
                    need(digest(response.read()) == hashes[path], f'public Central bytes differ: {path}')
            with tempfile.TemporaryDirectory(prefix='baseline-central-') as temporary:
                consumers(Path(temporary) / 'consumer', ROOT)
            print('PASS: all six public Central payloads match the release manifest')
    except (ValueError, OSError, KeyError, ET.ParseError, BadZipFile, subprocess.CalledProcessError) as error:
        parser.exit(1, f'Central release check failed: {error}\n')


if __name__ == '__main__':
    main()
