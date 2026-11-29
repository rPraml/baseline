# Candidate security checks

The reusable Java workflow runs provider-controlled checks at `job.workflow_sha` on the exact event commit. The isolated Maven job reconciles a temporary CycloneDX SBOM against per-module dependency trees. The inventory includes transitive production and test dependencies. It is build evidence, not a release SBOM, and is not published.

**Licenses.** The [global policy](../profiles/security.md) allows Apache-2.0, MIT, EPL-1.0, EPL-2.0, BSD-2-Clause and BSD-3-Clause. Project additions require protected approval. A genuine SPDX `OR` needs one approved alternative; `AND` needs approval for every applicable term. Flat ambiguous metadata is held unless the exact purl, SHA-256 and license IDs match [version-specific upstream evidence](../scripts/maven-license-evidence.json) restoring the expression. That evidence is not component approval. Unknown or unapproved terms block; license and notice obligations still apply.

**OSV.** For each scanner advisory group on a matched package version, use the highest attributable CVSS v3.1/v4 base score: 0–3.9 informational, 4.0–6.9 warning, and 7.0–10 blocking. Do not substitute a severity label, older CVSS version, or threat/environmental modifier for a base score. Unscored or indeterminate findings require documented manual assessment. Invalid evidence and scanner/configuration errors block; there is no automated exception.

This dependency inventory is not a complete inventory of all executed or shipped code. Maven build plugins, Maven extensions/toolchains, shaded or embedded code outside the resolved graph, and container images are not covered by the temporary dependency BOM/OSV check. In particular, this is not image scanning: Trivy image checks remain a separate requirement and are not represented as passing here. Release SBOM creation/binding, signatures and provenance are also outside this candidate workflow.

Gitleaks scans introduced commit history on PRs (including the tested merge) and history on main, using a temporary default configuration and empty ignore file; output is redacted. Formatter execution is compatibility-only, not security clearance. The workflow's separate clearance job remains blocking. Do not infer that these candidate jobs are required checks: owner decision #12 is still needed before required-check adoption, and formatter security clearance #9 still blocks promotion. No consumer branch protection or production adoption is configured here.

The provider workflow/script revision and project policy are separate trust inputs: the reusable provider is checked out at `job.workflow_sha`; the Java runner reads the normal project policy from the Git base revision. Build/POM/wrapper/config/policy changes are rejected early for normal runs. Pull-request execution uses the detached event merge commit after verifying its base/head parents. Fresh isolated execution and regenerated reports reduce stale/forged evidence risks, but cannot attest that malicious project code honestly tests itself. No credentials are passed to Maven; the build has network access for dependency resolution and scanning, so isolation is not a claim that project code is benign.

## Local policy controls

From the repository root, with Python and Node.js available, use the same checksum or hash pins as CI:

```sh
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export PYTHONPATH="$work/python" BASELINE_CVSS_MODULE="$work/calculator.cjs"
python3 -m pip --isolated install --require-hashes --only-binary=:all: \
  --target "$PYTHONPATH" -r .github/baseline-security-requirements.txt
bash scripts/install-ci-check-tool cvss "$BASELINE_CVSS_MODULE"
python3 -B -m unittest discover -s scripts -p 'test_security_*.py'
```

Related: [candidate workflow](ci-candidate.md), [coverage checks](coverage-experiment.md), and the [implementation report](implementation-report-3-10.md).