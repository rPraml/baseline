#!/usr/bin/env python3
"""Offline Trivy 0.76.2 JSON triage for the Java 25 spike, not a release gate."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path


SCORE_FIELDS = {"V2Score", "V3Score", "V40Score"}
BANDS = ("at-or-above-7", "below-7", "unscored")


def scores_for(vuln):
    scores = {}
    for source, fields in (vuln.get("CVSS") or {}).items():
        for field, value in fields.items():
            if not field.endswith("Score") or value is None:
                continue
            if field not in SCORE_FIELDS or type(value) not in (int, float) or not 0 <= value <= 10:
                raise ValueError("unsupported or invalid CVSS score")
            scores[f"{source}/{field}"] = value
    return scores


def classify(result, vuln):
    scores = scores_for(vuln)
    maximum = max(scores.values(), default=None)
    band = "unscored" if maximum is None else "at-or-above-7" if maximum >= 7 else "below-7"
    return {
        "class": result["Class"], "type": result["Type"], "id": vuln["VulnerabilityID"],
        "package": vuln["PkgName"], "version": vuln["InstalledVersion"],
        "purl": (vuln.get("PkgIdentifier") or {}).get("PURL", ""),
        "path": vuln.get("PkgPath", ""), "scores": scores, "max_cvss": maximum, "band": band,
        "threshold_disagreement": bool(scores and min(scores.values()) < 7 <= maximum),
        "fix_hint": (vuln.get("FixedVersion") or "").strip(),
        "status": vuln.get("Status"), "severity_label": vuln.get("Severity"),
        "advisory_source": (vuln.get("DataSource") or {}).get("ID"),
    }


def summarize(rows):
    return {
        "rows": len(rows),
        "bands": {band: {"fix_hint": sum(r["band"] == band and bool(r["fix_hint"]) for r in rows),
                         "no_fix_hint": sum(r["band"] == band and not r["fix_hint"] for r in rows)}
                  for band in BANDS},
        "threshold_disagreements": sum(r["threshold_disagreement"] for r in rows),
    }


def inventory(path, expected=()):
    raw = path.read_bytes()
    data = json.loads(raw)
    if data["SchemaVersion"] != 2:
        raise ValueError("expected Trivy report schema 2")
    results = data.get("Results")
    if not isinstance(results, list) or not results:
        raise ValueError("no scan targets; incomplete inventory, not zero findings")
    targets = Counter()
    rows = []
    for result in results:
        packages = result.get("Packages")
        vulns = result.get("Vulnerabilities")
        if vulns is None:
            vulns = []
        if not isinstance(vulns, list) or (packages is not None and not isinstance(packages, list)):
            raise ValueError("invalid scan result")
        if packages or vulns:
            targets[(result["Class"], result["Type"])] += len(packages or [])
            rows.extend(classify(result, vuln) for vuln in vulns)
    if not targets:
        raise ValueError("no inventoried packages or findings; incomplete inventory")
    missing = set(expected) - {kind for _, kind in targets}
    if missing:
        raise ValueError(f"expected inventory type(s) missing: {', '.join(sorted(missing))}")
    summary = {
        "report_sha256": sha256(raw).hexdigest(), "artifact_type": data["ArtifactType"],
        "image_id": (data.get("Metadata") or {}).get("ImageID"), "created_at": data.get("CreatedAt"),
        "trivy_version": (data.get("Trivy") or {}).get("Version"),
        "totals": summarize(rows),
        "targets": [{"class": category, "type": kind, "package_records": count,
                     **summarize([r for r in rows if (r["class"], r["type"]) == (category, kind)])}
                    for (category, kind), count in sorted(targets.items())],
    }
    return summary, rows


def delta(previous, current):
    # Do not use image tags, scanner fingerprints or layers as comparison keys.
    fields = ("class", "type", "id", "package", "version", "purl", "path")

    def counts(rows):
        return Counter(tuple(row[field] for field in fields) for row in rows)

    before, after = counts(previous), counts(current)

    def entries(diff):
        return [{**dict(zip(fields, key)), "rows": n} for key, n in sorted(diff.items())]

    def triage_states(rows):
        states = {}
        for row in rows:
            key = tuple(row[field] for field in fields)
            # Sets avoid reporting a changed assessment solely from differing multiplicity.
            state = json.dumps({k: v for k, v in row.items() if k not in fields}, sort_keys=True)
            states.setdefault(key, set()).add(state)
        return states

    old_states, new_states = triage_states(previous), triage_states(current)
    changed = [{**dict(zip(fields, key)),
                "previous": [json.loads(state) for state in sorted(old_states[key])],
                "current": [json.loads(state) for state in sorted(new_states[key])]}
               for key in sorted(before.keys() & after.keys()) if old_states[key] != new_states[key]]
    return {"newly_observed": entries(after - before), "no_longer_observed": entries(before - after),
            "retained_with_changed_triage_data": changed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--expect-type", action="append", default=[], help="required current inventory type; repeatable")
    parser.add_argument("--previous", type=Path, help="compare against a previous report (prefer the same scan scope)")
    parser.add_argument("--rows", action="store_true", help="include individual findings (keep output local)")
    args = parser.parse_args()
    try:
        output, rows = inventory(args.report, args.expect_type)
        if args.rows:
            output["findings"] = rows
        if args.previous:
            output["previous"], previous = inventory(args.previous)
            output["delta"] = delta(previous, rows)
        print(json.dumps(output, indent=2, sort_keys=True))
    except (OSError, ValueError, AttributeError, KeyError, TypeError) as error:
        parser.exit(2, f"triage: {error}\n")


if __name__ == "__main__":
    main()
