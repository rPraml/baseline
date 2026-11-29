# Implementation report: issues #3 and #10 (draft)

This is incomplete work for review, not Baseline Verify or a merge recommendation. The experimental scripts and candidate workflows must not be adopted as required gates. See the linked component documents for trust boundaries and unresolved owner decisions.

## Local evidence

- `TMPDIR=/home/roland/.cache/baseline-task-tmp python3 -B -m unittest discover -s scripts -p 'test_*.py' -v`: 17 passed, 4.26 s wall. Includes existing local-mode tests and new formatter, coverage and OSV controls.
- `python3 -B -m unittest discover -s spikes/java25/coverage -p 'test*.py' -v`: 17 passed, 1.45 s wall.
- Fresh isolated multi-module fixture with Maven 4.0.0-rc-7, Java 25 and a warm offline local repository: `clean verify` succeeded in 15.94 s wall. Two tests ran. Two changed executable lines across two modules measured 2/2; an altered report digest produced ERROR. The manifest was created locally and is not trusted provenance. One repair: `/usr/bin/time` was unavailable, so Bash `time` was used. Earlier fresh build attempt failed with `/tmp` full; using disk-backed `TMPDIR` resolved it.
- Actual selected formatter image: malformed fixture check failed; write, recheck and idempotence passed, generated output unchanged. The repository check found four Java files requiring formatting. The image remains uncleared (#9).
- OSV live scan detected the vulnerable Log4j fixture. A real aggregate fixture SBOM scan found no vulnerabilities but still returned ERROR because clearance and policy remain unresolved. Neither establishes SBOM completeness.

An independent review of the scripts found no high-priority defects but did not independently repeat the real-tool tests. An independent workflow review identified that root-reactor PIT profile activation and clean-runner Maven resolution are unproven; the scheduled candidate is permanently red and is not a usable Deep gate. Java is pinned only to a major version. Hosted timing and cost remain unmeasured until a hosted run is available; AI cost is not measured.

## Outstanding blockers

Trusted immutable policy and build/report binding, module completeness, test skip and stale-data enforcement, 95% security-critical scope and gate, semantic-change hold, and full per-module overall and changed coverage are not implemented. Formatter #9 security/license clearance, Gitleaks, license/security checks, Sonar modes, verified scheduled PIT, positive and negative hosted controls and trusted required-check configuration are also outstanding. The scanner rejects all findings and never grants clearance on no findings; CVSS and unscored policy need owner decisions. No protection, publication, release, consumer configuration, waiver, or infrastructure change is authorized by this draft. Do not close either issue on this evidence.
