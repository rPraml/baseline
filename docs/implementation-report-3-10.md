# Implementation report: #3 and #10

> Historical evidence. [Current standards](../STANDARDS.md) supersede these policies and commands. The previous implementation is available at [the pre-#24 revision](https://github.com/rPraml/baseline/tree/fcacba0f0082134c1473f9a99ad767f52e23ee21).

**Policy/status update:** [PR #21 finalization and pilot checklist](implementation-report-finalization.md) is authoritative for the approved 1.0 scope. Earlier phases below retain historical evidence, not current blockers: applications may use classpath/JPMS; PIT classpath and classpath AOT/native are approved; Ebean and optional formatter/Sonar work do not block Baseline. Trusted automated non-executable coverage N/A needs no per-case human approval. #11/#12 remain release prerequisites.

**Draft, not rollout approval.** [PR #16](https://github.com/rPraml/baseline/pull/16) keeps the production-clearance check red. The draft exercises the reusable workflow on a credential-free `pull_request` trigger; no merge was needed to run it. No protection changes, secrets configuration, releases, consumer changes, security waivers or publication were made.

## What is implemented

- Reusable Java 25 / Maven 4 `clean verify` with full action SHA and tool digest pins. Standard Maven goals produce coverage reports, dependency trees, and a temporary CycloneDX SBOM. Maven runs as a separate unprivileged user against a fresh snapshot of the exact event commit. The reusable workflow checks out its own scripts at its workflow revision; normal project policy comes from the protected comparison base, not the PR.
- Java evidence validation across the selected reactor: applicable Surefire/Failsafe reports, skips, missing and stale evidence, module/class inventory, independent JaCoCo regeneration, 80% overall line and branch coverage, 90% changed executable-line coverage, and 95% line coverage over explicitly listed critical files. PR changed-coverage N/A is nonzero pending explicit justification and trusted human approval under #12. Verified same-commit main/nightly builds report changed coverage as not applicable without a review hold; other checks remain required. Missing executable-line evidence is ERROR, not N/A.
- Parallel redacted Gitleaks and scoped IntelliJ formatter compatibility checks. The four reported Java formatting violations were fixed; there were no XML edits. Formatter compatibility does not clear #9.
- Maven dependency tree/SBOM reconciliation, global SPDX license checks and OSV with the owner-approved highest attributable CVSS v3.1/v4 base score bands. Scores under 4 are informational, 4–6.9 warn, and scores at 7 or above, unscored findings and scanner errors block. A clean scan does not establish license obligations or supply-chain completeness. Maven, test, coverage and SBOM evidence are reused within one job rather than promoted from a PR artifact.
- Sonar main/nightly off/advisory/required modes. Only trusted main events can analyze with a project-scoped token. Nightly calls the same reusable PIT path exercised from the draft PR; that path verifies machine-readable mutation results independently of Maven's exit status. No Sonar token or hosted service was configured here.

## Independent review follow-up

The reusable workflow selects no-comparison mode only for verified non-PR main events with identical commits. PR runs still take the comparison path. The reactor inventory accepts literal, top-level `<modules>` from conventional Maven 4.0.0-namespace POMs, including nested aggregators. Profile-declared modules (active or inactive) and `<subprojects>` syntax are rejected before Maven runs. Profiles that do not change reactor membership remain usable, including PIT.

- **Local same-commit Deep control:** real Maven verify, JaCoCo, CycloneDX/OSV/licenses, and PIT passed; the validator reported changed coverage as not applicable and exited 0 in 76.6 s. This exercised the nightly validator path, not the hosted schedule.
- **Reactor controls:** the repository's conventional root reactor passed preflight, and the existing `fixtures/multi-module` reactor was rejected because it declares modules in profiles. Regression tests cover active and inactive profiles in root and nested POMs, an accepted literal nested reactor, and rejected `<subprojects>` syntax. Coverage controls confirm that critical coverage can still fail in no-comparison mode and that different commits cannot use that mode.
- **Hosted PR rerun:** [run 46263447367](https://github.com/rPraml/baseline/actions/runs/46263447367) (`3b60558`) completed in 89 s. All 57 script and 17 historical coverage tests passed. The Maven job retained exit 3 for PR N/A, while license checks (51 external components), OSV, PIT (2/2), Gitleaks, and formatter compatibility passed. The separate rollout check remains blocked by #9/#12.

## Local verification

| Control | Result and wall time |
| --- | --- |
| Python scripts and historical suites | 52 script tests, 17 changed-coverage spike tests and 6 security spike tests passed (5.3 s, 1.9 s and 0.1 s wall). Controls cover missing/stale JaCoCo data, missing/skipped suites, class/report mismatch, changed/security-critical shortfall, inline constants, genuine SPDX `OR`/`AND`/`WITH`, flat metadata and evidence mismatch, real CVSS threshold boundaries and base-only scoring, scanner errors and Sonar states. |
| Standard root `clean verify`, empty local Maven repository | Eight-module build passed in 49.3 s. |
| Real verifier, two covered edits in separate Maven modules | 2/2 changed and 4/4 designated fixture-critical lines; exit 0, 70.0 s with fresh Maven state. |
| Real verifier, uncovered changed line also designated critical | All per-module overall coverage passed; changed and security-critical both 0/1, exit 1 in 51.5 s. |
| Earlier local exact draft build (with security and Deep) | Maven verify, seven tests, 4/4 fixture-critical lines, 52 resolved dependencies across 8 modules (58 BOM components), no OSV findings and PIT 2/2. Total 98.0 s with a fresh local repository. It predated the policy update; evaluating that same evidence with the new license gate clears all 51 external components. |
| Warm real PIT positive and weak-test negative | Positive 2/2 (100%) in 8.7 s. Negative unit tests passed in 11.5 s, then PIT rejected 1/2 (50%) against 75% in 5.4 s. |
| Official cached formatter | Initial check found 4 files. Write and recheck: 43 files passed (7 s final check), no XML changes. Earlier real-image negative/write/idempotence control passed and generated output stayed untouched. |
| Live security tools | Gitleaks passed a clean temporary history in 0.58 s and rejected a synthetic redacted token in 0.53 s despite a PR-local config and inline allowance. OSV/CVSS classified the synthetic vulnerable SBOM in 0.94 s (three blocking, five warnings, exit 1). A no-findings scan never clears unrelated gates. |

Both clean experiments used Maven 4.0.0-rc-7 and Java 25. The local controls use a disk-backed scratch directory because `/tmp` was full. Actionlint 1.7.12 accepted the workflows with only its stale schema for GitHub's documented `job.workflow_repository`/`job.workflow_sha` fields suppressed; hosted checkout verified those values. The original separate two-Java-module plus resource-only fixture also passed warm offline `clean verify` in 15.94 s and gave 2/2 in the historical multi-root calculator.

## Hosted PR evidence

Policy validation [run 46254228387](https://github.com/rPraml/baseline/actions/runs/46254228387) (`9269d98`, `pull_request`) completed in **89 s wall time** from run start (**158 s summed job elapsed**). The reusable jobs ran in parallel:

| Job | Hosted result | Elapsed |
| --- | --- | ---: |
| Maven, coverage, SBOM, licenses and PIT | Maven succeeded (41.810 s), 7 tests without skips, 4/4 fixture-critical lines, overall coverage passed, CycloneDX reconciled 52 dependencies / 58 components, 51 external licenses passed, OSV reported no findings, PIT killed 2/2. **Exit 3:** no changed executable lines in this reactor; N/A awaits #12 approval. | 85 s |
| IntelliJ Java/XML | Passed compatibility; #9 clearance still blocked. | 41 s |
| Gitleaks | Passed redacted repository scan. | 8 s |
| Script regression tests | Passed 51 script and 17 historical tests, before the additional live-calculator boundary regression. | 21 s |
| Rollout clearance | Intentionally failed for #9/#12. | 3 s |

**All nine prior license holds are resolved.** Compared with [the earlier run](https://github.com/rPraml/baseline/actions/runs/46252514916), six JUnit components pass the global EPL-2.0 rule directly. Logback Core and Classic 1.5.38 and Jakarta Annotations 3.0.0 pass via the EPL-2.0 choice in upstream `OR` terms. [The provider evidence](../scripts/maven-license-evidence.json) matches the exact purl, SHA-256 and license IDs to the upstream expression; it is not a component approval or a GPL/LGPL exception. The chosen EPL-2.0 license and notices still apply. This was a PR run, not a cron execution or a configured hosted Sonar analysis.

## Remaining blockers and review handoff

1. **Protected enforcement (#12):** independently review the provider pin, immutable event and policy inputs, isolation, report evidence, and the protected workflow for accepting a documented, commit-bound coverage N/A justification. CI currently accepts no waiver or PR-controlled approval. Production needs an owner-reviewed module and security-critical policy; the fixture `Service.java` selection is synthetic. Report regeneration cannot prove arbitrary build code tested itself honestly.
2. **Formatter clearance (#9):** compatibility and scope passed, not security clearance. Image vulnerabilities and unscored findings, the JBR/native inventory, and license/notice obligations still need review. No waiver, image change, or broad copyleft allowance was made.
3. **Sonar and scheduling:** keep Sonar advisory until a configured HTTPS service and project token can be exercised against a passing gate, a failing gate, and an outage. The PR validates the PIT execution path, not a default-branch cron event.
4. **Release and additional security checks:** release SBOMs and attestations must use the exact verified release bytes in a separately authorized release workflow. The temporary Maven graph excludes Maven plugins, embedded/shaded/native payloads and image contents. No platform settings or publication workflow were changed.

No cross-event dependency cache was trusted or used; Maven downloads are reused within each job only. Review opt-in restore-only caching from a protected main build if measurements justify it. Billed runner cost and aggregate AI cost were not available; elapsed job times do not represent billed cost. The initial independent review covered the earlier prototype; production enforcement and owner approval are still pending.
