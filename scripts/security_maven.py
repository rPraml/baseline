"""Reconcile CycloneDX with the effective Maven reactor and check dependency licenses."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET
from urllib.parse import parse_qs, unquote

from license_expression import AND, OR, ExpressionError, get_spdx_licensing

import security_osv

GLOBAL_LICENSES = frozenset({'Apache-2.0', 'MIT', 'EPL-1.0', 'EPL-2.0', 'BSD-2-Clause', 'BSD-3-Clause'})
SPDX = get_spdx_licensing()
EVIDENCE = Path(__file__).with_name('maven-license-evidence.json')

BOM = 'target/baseline-security-bom.json'
TREE = 'target/baseline-dependencies.json'
GOALS = [
    'org.apache.maven.plugins:maven-dependency-plugin:3.11.0:tree',
    'org.cyclonedx:cyclonedx-maven-plugin:2.9.3:makeAggregateBom',
    '-DoutputType=json', f'-DoutputFile={TREE}', '-DoutputFormat=json',
    '-DoutputName=baseline-security-bom', '-DincludeBomSerialNumber=false',
    '-DincludeCompileScope=true', '-DincludeProvidedScope=true', '-DincludeRuntimeScope=true',
    '-DincludeSystemScope=true', '-DincludeTestScope=true',
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def coordinate(node):
    require(isinstance(node, dict), 'invalid Maven dependency node')
    keys = ('groupId', 'artifactId', 'version')
    require(all(isinstance(node.get(k), str) and node[k] for k in keys) and isinstance(node.get('classifier', ''), str),
            'incomplete Maven dependency coordinate')
    return tuple(node[k] for k in keys) + (node.get('classifier', ''),)


def purl(component):
    value = component.get('purl')
    require(isinstance(value, str) and value.startswith('pkg:maven/'), 'missing Maven purl in SBOM')
    location, _, query = value[len('pkg:maven/'):].partition('?')
    name, _, version = location.rpartition('@')
    group, _, artifact = name.partition('/')
    qualifiers = parse_qs(query)
    classifier = qualifiers.get('classifier', [''])
    require(group and artifact and '/' not in artifact and version and len(classifier) == 1 and '#' not in value,
            'invalid Maven purl in SBOM')
    return (unquote(group), unquote(artifact), unquote(version), classifier[0])


def graphs(trees):
    roots, required = set(), set()
    for tree in trees:
        root = coordinate(tree)
        require(root not in roots, 'duplicate reactor dependency tree')
        roots.add(root)
        queue = [tree]
        while queue:
            node = queue.pop()
            children = node.get('children', [])
            require(isinstance(children, list), 'invalid Maven dependency children')
            for child in children:
                required.add(coordinate(child))
            queue.extend(children)
    require(roots, 'no Maven dependency trees')
    return roots, required


def allows_expression(expression, approved):
    if not expression or re.search(r'\b(?:DocumentRef|LicenseRef)-', expression, re.I):
        return False
    try:
        tree = SPDX.parse(expression, validate=True, strict=True)
    except ExpressionError:
        return False

    def allowed(node):
        if isinstance(node, OR):
            return any(allowed(term) for term in node.args)
        if isinstance(node, AND):
            return all(allowed(term) for term in node.args)
        # WITH is a single license+exception term; never approve from the base ID alone.
        return str(node) in approved

    return tree is not None and allowed(tree)


def declared_expression(component, evidence):
    entries = component.get('licenses', [])
    require(isinstance(entries, list), 'invalid CycloneDX license choices')
    ids = []
    for entry in entries:
        require(isinstance(entry, dict), 'invalid CycloneDX license choice')
        if len(entries) == 1 and isinstance(entry.get('expression'), str) and 'license' not in entry:
            return entry['expression'], None
        license_ = entry.get('license')
        if not isinstance(license_, dict) or 'expression' in entry:
            return None, None
        value = license_.get('id')
        if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.+-]*', value):
            return None, None
        ids.append(value)
    if len(ids) == 1:
        return ids[0], None
    # A flattened Maven list is not proof of OR (even if the IDs are known). Only
    # restore a relationship established by upstream for these exact artifact bytes.
    record = evidence.get(component.get('purl'))
    if record and sorted(ids) == sorted(record['ids']):
        hashes = component.get('hashes', [])
        require(isinstance(hashes, list) and all(isinstance(h, dict) for h in hashes), 'invalid CycloneDX hashes')
        if [h.get('content') for h in hashes if h.get('alg') == 'SHA-256'] == [record['sha256']]:
            return record['spdx'], record['source']
    return None, None


def check(bom_bytes, trees, allowed):
    roots, required = graphs(trees)
    bom = json.loads(bom_bytes)
    require(isinstance(bom, dict) and bom.get('bomFormat') == 'CycloneDX', 'not a CycloneDX BOM')
    components = bom.get('components', [])
    require(isinstance(components, list) and all(isinstance(c, dict) for c in components), 'invalid BOM components')
    root = purl(bom.get('metadata', {}).get('component', {}))
    require(root in roots, 'BOM project differs from Maven reactor')
    by_package = {}
    for component in components:
        key = purl(component)
        require(key not in by_package, f'duplicate Maven component {key!r}')
        by_package[key] = component
    missing = required - by_package.keys() - {root}
    require(not missing, f'Maven dependencies missing from BOM: {sorted(missing)!r}')
    print(f'PASS CycloneDX inventory: {len(required)} resolved Maven dependencies across {len(roots)} modules; '
          f'{len(components)} listed components')
    denied = []
    external = by_package.keys() - roots
    approved = GLOBAL_LICENSES | set(allowed)
    evidence = json.loads(EVIDENCE.read_text(encoding='utf-8'))
    for key in sorted(external):
        expression, source = declared_expression(by_package[key], evidence)
        if not allows_expression(expression, approved):
            denied.append(key)
            print(f'FAIL license policy: {key!r}: {expression!r}; unapproved or ambiguous, review required')
        elif source:
            print(f'PASS license evidence: {key!r}: {expression}; upstream expression {source}')
    if not external:
        print('N/A dependency licenses: reconciled inventory has no external Maven dependencies')
    elif not denied:
        print(f'PASS dependency licenses: {len(external)} external Maven components match the allowlist')
    return not denied, len(components)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scanner', required=True, type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    # Check the root reactor, including its transitive/test fixture dependencies.
    ns = {'m': 'http://maven.apache.org/POM/4.0.0'}
    modules = ET.parse(root / 'pom.xml').findall('./m:modules/m:module', ns)
    tree_paths = [root / TREE, *(root / module.text / TREE for module in modules)]
    bom = root / BOM
    for path in [bom, *tree_paths]:
        path.unlink(missing_ok=True)
    subprocess.run(['mvn', '-B', '-ntp', *GOALS], cwd=root, check=True)
    licensed, _ = check(bom.read_bytes(), [json.loads(path.read_text()) for path in tree_paths], ())
    scanned = security_osv.run(bom, args.scanner)
    return int(not licensed or scanned != 0)


if __name__ == '__main__':
    raise SystemExit(main())