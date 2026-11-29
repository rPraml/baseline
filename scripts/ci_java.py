#!/usr/bin/env python3
"""Run a fresh Maven verify and check evidence for one conventional Java reactor."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from xml.parsers import expat
from zipfile import BadZipFile, ZipFile

from coverage_multi import coverage as jacoco
import security_maven
import security_osv

MAVEN_NS = {'m': 'http://maven.apache.org/POM/4.0.0'}
SUITES = {'surefire', 'failsafe'}
PASS, FAIL, ERROR, NA = 0, 1, 2, 3
BUILD_USER = 'baseline-build'


def need(condition, message):
    if not condition:
        raise ValueError(message)


def path_ok(path):
    return isinstance(path, str) and bool(re.fullmatch(r'[\w./-]+', path)) and jacoco.valid_path(path)


def load_policy(raw):
    policy = json.loads(raw)
    need(isinstance(policy, dict) and set(policy) == {'modules', 'security_critical', 'licenses', 'pit'},
         'invalid policy keys')
    modules = policy['modules']
    need(isinstance(modules, dict) and '.' in modules, 'policy must name root module as .')
    for module, kind in modules.items():
        need(module == '.' or path_ok(module), f'invalid module path: {module!r}')
        need(kind in ('pom', 'resources') or (isinstance(kind, list) and kind and len(set(kind)) == len(kind)
             and set(kind) <= SUITES), f'invalid module applicability: {module!r}')
    critical = policy['security_critical']
    need(isinstance(critical, list) and all(path_ok(p) and p.endswith('.java') for p in critical)
         and len(set(critical)) == len(critical), 'security-critical scope must list exact Java paths (or explicit [])')
    for key in ('licenses', 'pit'):
        need(isinstance(policy[key], list) and all(isinstance(p, str) and p for p in policy[key])
             and len(set(policy[key])) == len(policy[key]), f'invalid {key} list')
    need(all(isinstance(modules.get(p), list) for p in policy['pit']), 'PIT target must be an applicable Java module')
    return policy


def source_root(module):
    return str(PurePosixPath(module) / 'src/main/java')


def snapshot(git, head, out):
    """Materialize Git blobs, bypassing checkout filters, symlinks and export-ignore."""
    entries = git.run('ls-tree', '-r', '-z', '--full-tree', head).split(b'\0')[:-1]
    for entry in entries:
        metadata, name = entry.split(b'\t', 1)
        mode, _, oid = metadata.split(b' ')
        path = Path(os.fsdecode(name))
        need(mode in jacoco.REGULAR and '.git' not in path.parts and 'target' not in path.parts,
             f'unsupported tracked path (symlink, submodule or build output): {name!r}')
        dst = out / path
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(git.run('cat-file', 'blob', oid))
        if mode == b'100755':
            dst.chmod(0o755)
    return [os.fsdecode(entry.split(b'\t', 1)[1]) for entry in entries]


def plain_path(root, relative):
    path = Path(relative)
    for index in range(1, len(path.parts) + 1):
        need(not (root / Path(*path.parts[:index])).is_symlink(), f'symlink in evidence: {relative!s}')
    return root / path


def read_file(root, relative, start, end, max_size=16 * 1024 * 1024):
    file = plain_path(root, relative)
    info = file.stat()
    need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and 0 < info.st_size <= max_size,
         f'invalid evidence file: {relative!s}')
    need(start <= info.st_mtime_ns <= end, f'evidence outside this build: {relative!s}')
    return file.read_bytes()


def xml(data):
    need(not re.search(rb'<!\s*(DOCTYPE|ENTITY)', data, re.I) and b'\0' not in data, 'unexpected XML declarations')
    return ET.fromstring(data)


def reactor(project, modules):
    seen = set()

    def visit(name):
        need(name in modules and name not in seen, f'undeclared or repeated reactor module: {name}')
        seen.add(name)
        pom = xml((project / name / 'pom.xml').read_bytes())
        need(pom.tag == f'{{{MAVEN_NS["m"]}}}project', f'unsupported POM namespace or root: {name}')
        need(pom.find('./m:profiles/m:profile/m:modules', MAVEN_NS) is None,
             f'profile-declared modules are unsupported: {name}')
        need(pom.find('./m:subprojects', MAVEN_NS) is None
             and pom.find('./m:profiles/m:profile/m:subprojects', MAVEN_NS) is None,
             f'Maven subprojects syntax is unsupported: {name}')
        kind = pom.findtext('m:packaging', 'jar', MAVEN_NS).strip()
        need((kind == 'pom') == (modules[name] == 'pom'), f'packaging/applicability mismatch: {name}')
        for mod in pom.findall('./m:modules/m:module', MAVEN_NS):
            path = (mod.text or '').strip()
            need(path_ok(path), f'nonliteral module path: {path!r}')
            visit(str(PurePosixPath(name) / path))

    visit('.')
    need(seen == set(modules), 'reactor/policy module inventory mismatch')


def test_report(data, name):
    suite = xml(data)
    cases = suite.findall('testcase')
    need(suite.tag == 'testsuite' and cases and suite.get('tests', '').isdigit()
         and int(suite.get('tests')) == len(cases), f'invalid or empty test suite: {name}')
    need(all(suite.get(k) == '0' for k in ('errors', 'failures', 'skipped'))
         and not any(case.find(k) is not None for case in cases for k in ('error', 'failure', 'skipped')),
         f'test skips, failures or errors: {name}')
    return len(cases)


def threshold(label, hit, total, percent):
    if not total:
        print(f'N/A {label}: no applicable lines or branches')
        return NA
    status = PASS if 100 * hit >= percent * total else FAIL
    print(f'{"PASS" if status == PASS else "FAIL"} {label}: {hit}/{total}; requires >= {percent}%')
    return status


def collect(project, policy, start, end, regenerate=None):
    """Validate report and test inventory; record digests of files this run consumed."""
    evidence, sources = {}, {}
    overall_failed = False

    def read(path):
        data = read_file(project, path, start, end)
        evidence[str(path)] = hashlib.sha256(data).hexdigest()
        return data

    # Maven 4's reactor-local dependency repository lives under .mvn/target.
    expected_targets = {project / '.mvn/target', *(project / m / 'target' for m in policy['modules'])}
    unexpected = sorted(str(p.relative_to(project)) for p in set(project.rglob('target')) - expected_targets)
    need(not unexpected, f'unexpected target outside reactor inventory: {unexpected!r}')
    for module, suites in policy['modules'].items():
        target = Path(module) / 'target'
        classdir = plain_path(project, target / 'classes')
        class_files = list(classdir.rglob('*'))
        need(not any(f.is_symlink() for f in class_files), f'symlink in compiled classes: {module}')
        classes = {f.relative_to(classdir).as_posix()[:-6] for f in class_files if f.suffix == '.class'}
        if suites in ('pom', 'resources'):
            need(not classes and not any((project / module / 'src').rglob('*.java'))
                 and not any((project / target).glob('*-reports/TEST-*.xml')),
                 f'Java production/tests in no-Java module {module}')
            if suites == 'resources':
                jars = list((project / target).glob('*.jar'))
                need(jars, f'missing resource module artifact: {module}')
                for jar in jars:
                    with ZipFile(plain_path(project, target / jar.name)) as artifact:
                        need(not any(n.endswith('.class') for n in artifact.namelist()),
                             f'compiled classes in resource module artifact: {module}')
            print(f'N/A {module}: {suites} (no Java to test)')
            continue
        for suite in sorted(SUITES):
            folder = target / f'{suite}-reports'
            files = sorted(plain_path(project, folder).glob('TEST-*.xml'))
            if not files:
                need(suite not in suites, f'missing {suite} reports: {module}')
                print(f'N/A {module} {suite}: not required by policy and no suites ran')
            else:
                count = sum(test_report(read(folder / f.name), f.name) for f in files)
                print(f'PASS {module} {suite}: {count} tests, no skips')
        execution = read(target / 'jacoco.exec')
        need(len(execution) > 5 and execution.startswith(b'\x01\xc0\xc0'), f'invalid JaCoCo execution data: {module}')
        report = target / 'site/jacoco/jacoco.xml'
        document = jacoco.report_tree(read(report))
        rows = jacoco.read_report(project / report, evidence[str(report)])
        if regenerate:
            standalone = regenerate(project / target / 'jacoco.exec', classdir)
            digest = hashlib.sha256(standalone.read_bytes()).hexdigest()
            independent = jacoco.report_tree(standalone.read_bytes())
            need(rows == jacoco.read_report(standalone, digest)
                 and [s.attrib for s in document.findall('sessioninfo')] == [s.attrib for s in independent.findall('sessioninfo')]
                 and all(jacoco.counters(document, k) == jacoco.counters(independent, k) for k in ('LINE', 'BRANCH')),
                 f'Maven and independent JaCoCo reports disagree: {module}')
            evidence[f'independent:{module}'] = digest
            document = independent
        sessions = document.findall('sessioninfo')
        need(sessions and len({s.get('id') for s in sessions}) == len(sessions)
             and all(s.get('id') and all(re.fullmatch(r'[0-9]{1,16}', s.get(k, '')) for k in ('start', 'dump'))
                     and start // 10**6 <= int(s.get('start')) <= int(s.get('dump')) <= end // 10**6
                     for s in sessions), f'missing or stale JaCoCo sessions: {module}')
        expected_classes = {f for f in classes if f.rsplit('/', 1)[-1] not in ('module-info', 'package-info')}
        reported_classes = [c.get('name') for c in document.findall('package/class')]
        need(expected_classes and expected_classes <= set(reported_classes) <= classes
             and len(reported_classes) == len(set(reported_classes)), f'JaCoCo/compiled class inventory differs: {module}')
        sources[source_root(module)] = rows
        for kind in ('LINE', 'BRANCH'):
            missed, hit = jacoco.counters(document, kind)
            result = threshold(f'{module} overall {kind.lower()}', hit, hit + missed, 80)
            need(kind != 'LINE' or result != NA, f'no executable lines in Java module: {module}')
            overall_failed |= result == FAIL
    need(sources, 'no applicable Java modules')
    return evidence, sources, overall_failed


def coverage_gates(git, base, head, policy, sources, *, no_changed_comparison=False):
    need(not no_changed_comparison or base == head, 'no changed comparison requires identical base and head')
    critical_hit = critical_total = 0
    for name in policy['security_critical']:
        roots = [r for r in sources if name.startswith(r + '/')]
        need(len(roots) == 1, f'critical source outside Java scope: {name}')
        root = roots[0]
        key = name[len(root) + 1:].encode()
        entries = list(git.source_tree(head, name.encode()))
        need(len(entries) == 1 and entries[0][0] == name.encode() and entries[0][1] in jacoco.REGULAR,
             f'critical source deleted, moved or not regular: {name}')
        body = git.source(entries[0][2], name)
        need(jacoco.source_package(body, name) == key.rpartition(b'/')[0], f'critical Java package/path mismatch: {name}')
        rows = sources[root].get(key)
        need(rows and max(rows) <= len(body.split(b'\n')), f'critical source lacks usable line mappings: {name}')
        critical_hit += sum(ci > 0 for _, ci in rows.values())
        critical_total += sum(mi + ci > 0 for mi, ci in rows.values())
    critical = threshold('security-critical', critical_hit, critical_total, 95)
    need(not policy['security_critical'] or critical != NA, 'security-critical scope has no denominator')
    if no_changed_comparison:
        print('Not applicable: changed coverage is not evaluated for same-commit main/nightly builds')
        return FAIL if critical == FAIL else PASS
    if base == head:
        print('N/A changed coverage: no Java changes to compare')
        return NA if critical != FAIL else FAIL
    common = git.merge_base(base, head)
    hit = total = unmapped = 0
    for root, rows in sources.items():
        a, b, c = jacoco.measure(git, common, head, root.encode(), rows)
        hit, total, unmapped = hit + a, total + b, unmapped + c
    prefixes = tuple(r.encode() + b'/' for r in sources)
    removed = False
    for status, _, _, old_oid, new_oid, old, new in git.changes(common, head):
        if not old.startswith(prefixes) or not old.endswith(b'.java'):
            continue
        if status == b'D' or not new.startswith(prefixes) or not new.endswith(b'.java'):
            removed = True
        elif status != b'A' and old_oid != new_oid:
            # Added sources have no old blob; measure() already checks their complete changed-line scope.
            patch = git.run('diff', '--no-ext-diff', '--no-textconv', '--text', '--no-color', '-U0', old_oid, new_oid, '--')
            removed |= bool(re.search(rb'^@@ -[0-9]+(?:,[0-9]+)? \+[0-9]+,0 @@', patch, re.M))
    if removed:
        print('FAIL changed coverage: deleted Java scope or pure line removals cannot be classified as non-executable')
        return FAIL
    changed = threshold('changed executable lines', hit, total, 90)
    if FAIL in (critical, changed):
        return FAIL
    if changed == NA:
        print(f'N/A changed coverage: no changed executable Java lines ({unmapped} proven non-executable lines)')
        return NA
    return PASS


def run_maven(project, work, args, goals):
    env = {'PATH': f'{args.java}/bin:/usr/bin:/bin', 'JAVA_HOME': str(args.java), 'HOME': str(work / 'home'),
           'LC_ALL': 'C.UTF-8', 'TZ': 'UTC', 'MAVEN_OPTS': f'-Djava.io.tmpdir={work / "tmp"} -XX:-UsePerfData',
           'JAVA_TOOL_OPTIONS': '-XX:-UsePerfData'}
    command = [str(args.maven), '-B', '-ntp', '--global-settings', str(work / 'settings.xml'),
               '--settings', str(work / 'settings.xml'), f'-Dmaven.repo.local={work / "m2"}', *goals]
    if args.isolated:
        command = ['sudo', '-n', '-u', BUILD_USER, '--', '/usr/bin/env', '-i',
                   *(f'{k}={v}' for k, v in env.items()), *command]
    with tempfile.TemporaryFile(mode='w+b') as log:
        try:
            result = subprocess.run(command, cwd=project, env=env if not args.isolated else None,
                                    stdout=log, stderr=subprocess.STDOUT, timeout=900, check=False)
        finally:
            if args.isolated:
                killed = subprocess.run(['sudo', '-n', 'pkill', '-KILL', '-u', BUILD_USER], check=False)
                need(killed.returncode in (0, 1), 'could not stop leftover Maven processes')
        log.seek(0, os.SEEK_END)
        log.seek(max(0, log.tell() - 30_000))
        output = log.read().decode(errors='replace').replace('::', ': :')
    print(output, end='')
    return result.returncode == 0


def rebuild_report(args, work):
    def run(execution, classes):
        output = work / 'independent.xml'
        result = subprocess.run([str(args.java / 'bin/java'), '-XX:-UsePerfData', '-jar', str(args.jacoco_cli),
                                 'report', str(execution), '--classfiles', str(classes), '--xml', str(output)],
                                check=False, capture_output=True, timeout=60)
        need(result.returncode == 0 and output.is_file(), 'independent JaCoCo CLI report failed')
        return output
    return run


def mutation_report(data, module):
    result = xml(data)
    mutations = result.findall('mutation')
    need(result.tag == 'mutations' and mutations and all(m.get('status') for m in mutations),
         f'missing or invalid PIT mutation results: {module}')
    need(not any(m.get('status') in ('RUN_ERROR', 'MEMORY_ERROR', 'NON_VIABLE') for m in mutations),
         f'PIT reported mutation execution errors: {module}')
    return threshold(f'{module} PIT mutation', sum(m.get('status') == 'KILLED' for m in mutations), len(mutations), 75)


def mutation_gates(project, work, args, policy):
    need(policy['pit'], 'scheduled PIT requires named modules in protected policy')
    # Install reactor parents/plugins and fixture dependencies for module-specific PIT calls.
    if not run_maven(project, work, args, ['install']):
        print('FAIL PIT prerequisites (Maven install)')
        return FAIL
    outcome = PASS
    for module in policy['pit']:
        start = time.time_ns()
        succeeded = run_maven(project, work, args, ['-f', f'{module}/pom.xml', '-Pbaseline-pitest',
                             '-DmutationThreshold=75', '-DfailWhenNoMutations=true', '-DoutputFormats=XML',
                             'org.pitest:pitest-maven:1.30.2:mutationCoverage'])
        if not succeeded:
            print(f'FAIL PIT Maven goal: {module}')
            outcome = FAIL
            continue
        report = read_file(project, Path(module) / 'target/pit-reports/mutations.xml', start, time.time_ns())
        outcome = max(outcome, mutation_report(report, module))
    return outcome


def security_gates(project, work, args, policy, start, end):
    bom_data = read_file(project, security_maven.BOM, start, end)
    trees = [json.loads(read_file(project, Path(module) / security_maven.TREE, start, end))
             for module in policy['modules']]
    licensed, count = security_maven.check(bom_data, trees, policy['licenses'])
    if not count:
        print('N/A OSV: reconciled Maven inventory has no components')
        return PASS if licensed else FAIL
    bom = work / 'scanner-input.cdx.json'
    bom.write_bytes(bom_data)
    scanned = security_osv.run(bom, args.scanner)
    return scanned if licensed else FAIL


def main(args):
    git = jacoco.Git(args.repo)
    head, base = git.commit(args.head), git.commit(args.base)
    need(head.decode() == args.head and base.decode() == args.base, 'expected exact event commit IDs')
    need(git.commit('HEAD') == head, 'checkout differs from tested commit')
    need(not args.no_changed_comparison or base == head, 'no changed comparison requires identical base and head')
    policy = load_policy(args.candidate_policy.read_bytes() if args.candidate_policy else
                         git.run('show', base + b':.baseline/java.json'))
    if not args.candidate_policy and head != base:
        sensitive = lambda p: (p == b'pom.xml' or p.endswith(b'/pom.xml') or p.startswith(b'.mvn/')
                               or p in (b'mvnw', b'.baseline/java.json'))
        need(not any(sensitive(old) or sensitive(new) for *_, old, new in git.changes(git.merge_base(base, head), head)),
             'build/policy inputs changed; protected review required')
    with tempfile.TemporaryDirectory(prefix='baseline-java-') as directory:
        work = Path(directory)
        project = work / 'project'
        project.mkdir()
        files = snapshot(git, head, project)
        reactor(project, policy['modules'])
        hashes = {f: hashlib.sha256((project / f).read_bytes()).digest() for f in files}
        for folder in ('home', 'tmp', 'm2'):
            (work / folder).mkdir()
        (work / 'settings.xml').write_text('<settings/>\n', encoding='utf-8')
        if args.isolated:
            work.chmod(0o755)
            subprocess.run(['sudo', '-n', 'chown', '-R', BUILD_USER,
                            *(str(work / f) for f in ('project', 'home', 'tmp', 'm2'))], check=True)
        start = time.time_ns()
        try:
            success = run_maven(project, work, args, ['-DskipTests=false', '-DskipITs=false', '-Dmaven.test.skip=false',
                                                    '-Djacoco.skip=false', 'clean', 'verify',
                                                    *(security_maven.GOALS if args.scanner else [])])
            end = time.time_ns()
            if not success:
                print('FAIL Maven clean verify')
                return FAIL
            need(all(hashlib.sha256(plain_path(project, f).read_bytes()).digest() == digest
                     for f, digest in hashes.items()), 'tracked build inputs changed during Maven verify')
            evidence, sources, failed = collect(project, policy, start, end, rebuild_report(args, work))
            print(json.dumps({'base': args.base, 'head': args.head, 'build': args.build,
                              'start_ns': start, 'end_ns': end, 'evidence_sha256': evidence}, sort_keys=True))
            result = coverage_gates(git, base, head, policy, sources, no_changed_comparison=args.no_changed_comparison)
            security = security_gates(project, work, args, policy, start, end) if args.scanner else PASS
            mutation = mutation_gates(project, work, args, policy) if args.deep else PASS
            if ERROR in (result, security, mutation):
                return ERROR
            if failed or FAIL in (result, security, mutation):
                return FAIL
            if result == NA:
                print('ACCEPTED N/A: changed coverage has no executable changed Java lines; all other gates passed')
                return PASS
            return PASS
        finally:
            if args.isolated:
                subprocess.run(['sudo', '-n', 'chown', '-hR', f'{os.getuid()}:{os.getgid()}', str(work)], check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('repo', 'maven', 'java', 'jacoco-cli'):
        parser.add_argument(f'--{key}', type=lambda p: Path(p).resolve(), required=True)
    for key in ('base', 'head', 'build'):
        parser.add_argument(f'--{key}', required=True)
    parser.add_argument('--candidate-policy', type=Path)
    parser.add_argument('--scanner', type=lambda p: Path(p).resolve())
    parser.add_argument('--deep', action='store_true')
    parser.add_argument('--no-changed-comparison', action='store_true', help='same-commit main/nightly builds only')
    parser.add_argument('--isolated', action='store_true', help='run Maven as the dedicated baseline-build user (Ubuntu hosted runner)')
    try:
        sys.exit(main(parser.parse_args()))
    except (OSError, ValueError, TypeError, BadZipFile, ET.ParseError, expat.ExpatError,
            subprocess.SubprocessError, jacoco.InputError) as exc:
        print(f'ERROR Java evidence: {exc}', file=sys.stderr)
        sys.exit(ERROR)
