# Implementation report: #3 and #10

**Draft, not rollout approval.** [PR #16](https://github.com/rPraml/baseline/pull/16) keeps the production-clearance check red. The draft exercises the reusable workflow on a credential-free `pull_request` trigger; no merge was needed to run it. No protection changes, secrets configuration, releases, consumer changes, security waivers or publication were made.

## What is implemented

- Reusable Java 25 / Maven 4 `clean verify` with full action SHA and tool digest pins. Standard Maven goals produce coverage reports, dependency trees, and a temporary CycloneDX SBOM. Maven runs as a separate unprivileged user against a fresh snapshot of the exact event commit. The reusable workflow checks out its own scripts at its workflow revision; normal project policy comes from the protected comparison base, not the PR.
- Java evidence validation across the entire selected reactor: applicable Surefire/Failsafe reports, skips, missing and stale evidence, module/class inventory, independent JaCoCo regeneration, 80% overall line and branch coverage, 90% changed executable-line coverage, and 95% line coverage over explicitly listed critical files. Java coverage has separate PASS/FAIL/N/A/ERROR outcomes. PR N/A holds for explicit review rather than passing, including changes to inline constants and ambiguities mixed with covered lines.
- Parallel redacted Gitleaks and scoped IntelliJ formatter compatibility checks. The four reported Java formatting violations were fixed; there were no XML edits. Formatter compatibility does not clear #9.
- Maven dependency tree/SBOM reconciliation, an SPDX license allowlist, and OSV. OSV errors and findings block, including scoreless findings; a clean scan proves neither license clearance nor supply-chain completeness. Maven, test, coverage and SBOM evidence are reused within a job rather than promoted from a PR artifact.
- Sonar main/nightly off/advisory/required modes. Only trusted main events can analyze with a project-scoped token. Nightly calls the same reusable PIT path exercised from the draft PR; that path verifies machine-readable mutation results independently of Maven's exit status. No Sonar token or hosted service was configured here.

## Local verification

| Control | Result and wall time |
| --- | --- |
| Python script and historical changed-coverage suites | 37 + 17 tests passed (about 4.5 s + 1.3 s). Includes missing/old JaCoCo sessions, stale files, missing/skipped suites, class and independent report mismatch, changed/security-critical shortfall, removed scope, inline constants, OSV error and license controls, and Sonar state tests. |
| Standard root `clean verify`, empty local Maven repository | Eight-module build passed in 49.3 s. |
| Real verifier, two covered edits in separate Maven modules | 2/2 changed and 4/4 designated fixture-critical lines; exit 0, 70.0 s with fresh Maven state. |
| Real verifier, uncovered changed line also designated critical | All per-module overall coverage passed; changed and security-critical both 0/1, exit 1 in 51.5 s. |
| Local exact draft build (with security and Deep) | Maven verify, seven tests, independent reports, 4/4 fixture-critical lines, 52 resolved dependencies across 8 modules (58 BOM components), no findings from live OSV, PIT 2/2. Changed coverage N/A; exit 1 due to 9 dependency-license holds. Total 98.0 s with a fresh local repository. |
| Warm real PIT positive and weak-test negative | Positive 2/2 (100%) in 8.7 s. Negative unit tests passed in 11.5 s, then PIT rejected 1/2 (50%) against 75% in 5.4 s. |
| Official cached formatter | Initial check found 4 files. Write and recheck: 43 files passed (7 s final check), no XML changes. Earlier real-image negative/write/idempotence control passed and generated output stayed untouched. |
| Live security tools | Gitleaks passed a clean temporary history in 0.58 s and rejected a synthetic redacted token in 0.53 s despite a PR-local config and inline allowance. OSV reported findings for the synthetic vulnerable SBOM (exit 1); a no-findings scan never clears unrelated gates. |

Both clean experiments used Maven 4.0.0-rc-7 and Java 25. The local controls use a disk-backed scratch directory because `/tmp` was full. Actionlint 1.7.12 accepted the workflows with only its stale schema for GitHub's documented `job.workflow_repository`/`job.workflow_sha` fields suppressed; hosted checkout verified those values. The original separate two-Java-module plus resource-only fixture also passed warm offline `clean verify` in 15.94 s and gave 2/2 in the historical multi-root calculator.

## Hosted PR evidence

[Run 46252514916](https://github.com/rPraml/baseline/actions/runs/46252514916) (`d9d7473`, `pull_request`) completed in **93 s wall time** from run start (about **161 s summed job elapsed**). The reusable jobs ran in parallel:

| Job | Hosted result | Elapsed |
| --- | --- | ---: |
| Maven, coverage, SBOM, licenses and PIT | Maven build succeeded (47.345 s), 7 tests without skips, 4/4 fixture-critical lines, per-module overall coverage passed, CycloneDX reconciled 52 dependencies / 58 components, OSV reported none, and PIT killed 2/2. **Job failed:** 9 license holds; changed coverage correctly reported N/A for this reactor on this PR. | 90 s |
| IntelliJ Java/XML | Passed compatibility; #9 clearance still blocked. | 39 s |
| Gitleaks | Passed redacted repository scan. | 13 s |
| Script regression tests | Passed. | 15 s |
| Rollout clearance | Intentionally failed for #9/#12. | 4 s |

The hosted run is not Deep clearance: it exercised the same PIT code path from a PR; GitHub did not fire the default-branch schedule or run a configured Sonar analyzer. Earlier candidate runs exposed Maven archive HTTP 429 and a YAML comment, two stray script markers, a mismatch when GitHub generated the PR merge against a newer main, and runner-private Maven installation permissions. These were corrected and do not recur in the completed run. No policy threshold was lowered. The hosted run still fails on the actual approval gates above.

## Owner decisions and limits

1. **Protected rollout (#12):** use an immutable required workflow from an approved protected enforcement mechanism with an owner-reviewed `.baseline/java.json`. Discuss a protected review for build/policy changes and changed-coverage N/A (including deletion and non-instruction changes); until then hold rather than adding a PR-controlled exception. Recommend explicit reviewed module and critical-path policy, with the fixture `Service.java` clearly synthetic. Regeneration and event binding reject stale evidence and report-only tampering, not deliberate fake instrumentation/test behavior from arbitrary application or Maven code; protected review and source control remain necessary.
2. **Licenses:** the candidate permissive-only list is a test policy, not owner approval. In the real fixture BOM it holds JUnit Platform/Jupiter (EPL-2.0), Logback (EPL-2.0/LGPL-2.1-only choices) and Jakarta Annotations (EPL-2.0/GPL-2.0-with-classpath-exception choices). Recommend reviewing and recording the exact selected license and obligations for multi-license components and an explicit test-dependency EPL review, rather than adding broad GPL/LGPL allowances. Alternatively replace components with already-approved equivalents.
3. **CVSS authority:** the scanner currently blocks every finding rather than silently letting low or unscored entries through. Recommend an owner-approved rule using the highest attributable CVSS v3.1/v4 base score, tracking disagreements and holding each unscored finding for documented manual assessment; the alternative is choosing one named scoring authority and holding when its score is absent. Do not infer scores from severity labels or grant automated exceptions. The project dependency graph does not inventory Maven plugins, embedded/shaded/native payloads or formatter image contents.
4. **Formatter (#9):** the owner-selected image/digest and style are unchanged. Compatibility is proven, but open image CVSS, unscored, license and JBR/native inventory work prevents production promotion. Recommend vendor remediation/evidence or a cleared updated official digest, not a waiver. Release SBOM publication and attestations require a separately authorized release workflow operating on the exact verified release bytes. No publish step was added; CodeQL/secret-scanning platform settings and image clearance were not changed.
5. **Sonar and scheduling:** keep advisory when unconfigured. To validate the actual main/nightly integration, configure a reachable HTTPS SonarQube Community Build endpoint and project-scoped token after owner readiness; then verify both a failing quality gate and an outage before selecting required. The PR exercises the same Maven/PIT path but is not a cron event. Scheduled execution and hosted Sonar are not established by these results.

No cross-event dependency cache was trusted or used; Maven downloads are reused within each job only. Review opt-in restore-only caching from a protected main build if measurements justify it. Billed runner cost and aggregate AI cost were not available; elapsed job times do not represent billed cost. The initial independent review covered the earlier prototype; production enforcement and owner approval are still pending.
