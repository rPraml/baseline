"""Reconcile CycloneDX with the effective Maven reactor and check dependency licenses."""
import json
from urllib.parse import parse_qs, unquote

BOM = 'target/baseline-security-bom.json'
TREE = 'target/baseline-dependencies.json'
GOALS = [
    'org.apache.maven.plugins:maven-dependency-plugin:3.9.0:tree',
    'org.cyclonedx:cyclonedx-maven-plugin:2.9.1:makeAggregateBom',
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


def declared_licenses(component):
    ids = []
    entries = component.get('licenses', [])
    require(isinstance(entries, list), 'invalid CycloneDX license choices')
    for entry in entries:
        require(isinstance(entry, dict), 'invalid CycloneDX license choice')
        if isinstance(entry.get('expression'), str) and 'license' not in entry:
            ids.append(entry['expression'])
        else:
            license_ = entry.get('license')
            require(isinstance(license_, dict) and 'expression' not in entry, 'invalid CycloneDX license object')
            # Unrecognized names need review, not substring or heuristic matching.
            license_id = license_.get('id')
            ids.append(license_id if isinstance(license_id, str) and license_id else None)
    return ids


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
    for key in sorted(external):
        licenses = declared_licenses(by_package[key])
        if not licenses or any(license_ not in allowed for license_ in licenses):
            denied.append((key, licenses))
            print(f'FAIL license policy: {key!r}: {licenses!r}; approval required')
    if not external:
        print('N/A dependency licenses: reconciled inventory has no external Maven dependencies')
    elif not denied:
        print(f'PASS dependency licenses: {len(external)} external Maven components match the allowlist')
    return not denied, len(components)
EOF