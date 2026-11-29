#!/usr/bin/env python3
"""Experimental multi-root changed-line measurement; not a trusted CI gate."""
import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from xml.parsers import expat

SPIKE = Path(__file__).resolve().parents[1] / "spikes/java25/coverage/changed_coverage.py"
spec = importlib.util.spec_from_file_location("changed_coverage", SPIKE)
coverage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(coverage)


def evaluate(repo, base_ref, head_ref, manifest):
    coverage.need(isinstance(manifest, list) and manifest, "expected a nonempty module list")
    git = coverage.Git(repo)
    base, head = git.commit(base_ref), git.commit(head_ref)
    merge_base = git.merge_base(base, head)
    roots = []
    totals = [0, 0, 0]
    for module in manifest:
        coverage.need(isinstance(module, dict) and set(module) == {"source_root", "report", "report_head", "report_sha256"},
                      "expected source_root, report, report_head and report_sha256 for each module")
        root, report, report_head, sha = (module[k] for k in ("source_root", "report", "report_head", "report_sha256"))
        coverage.need(all(isinstance(x, str) and x for x in (root, report, report_head, sha)), "invalid module fields")
        coverage.need(coverage.valid_path(root), "expected a canonical repository-relative source root")
        coverage.need(not any(root == r or root.startswith(r + '/') or r.startswith(root + '/') for r in roots),
                      "duplicate or overlapping source roots")
        roots.append(root)
        coverage.need(report_head == head.decode(), "report head differs from the evaluated head")
        sources = coverage.read_report(report, sha)
        counts = coverage.measure(git, merge_base, head, root.encode(), sources)
        print(f"module {root}: {counts[0]}/{counts[1]} changed executable lines; {counts[2]} non-executable")
        totals = [a + b for a, b in zip(totals, counts)]
    covered, executable, nonexecutable = totals
    if not executable:
        print(f"N/A: no changed executable lines ({nonexecutable} non-executable); review required")
        return 3
    passed = 100 * covered >= coverage.THRESHOLD * executable
    print(f"{'PASS' if passed else 'FAIL'}: {covered}/{executable} changed executable lines; "
          f"{nonexecutable} non-executable; required >= {coverage.THRESHOLD}%")
    return 0 if passed else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--base', required=True)
    parser.add_argument('--head', required=True)
    parser.add_argument('--manifest', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        return evaluate(args.repo, args.base, args.head, json.loads(args.manifest.read_text(encoding='utf-8')))
    except (coverage.InputError, OSError, ValueError, TypeError, expat.ExpatError, subprocess.SubprocessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
