# Java CI implementation and adoption

The reusable `.github/workflows/maven-candidate.yml` checks implementation quality/security, **not release authorization**.
`candidate=true` selects Baseline's fixture-only inventory; normal callers use their protected `.baseline/java.json` from
the verified base. `deep=true` adds PIT for the protected target list at the unchanged 75% threshold. PR validation
exercises that path; main pushes verify, and scheduled/manual main runs add mutation checks. Required numeric coverage
is 80% overall line/branch, 90% changed executable lines, and 95% security-critical lines.

The workflow is pinned by full SHA when adopted. It checks out provider code using `job.workflow_repository` /
`job.workflow_sha`, binds PR merge parents to event head/base, snapshots regular Git blobs, validates the declared reactor,
and runs Maven as an unprivileged build user with fresh home/settings/cache. Fresh test reports cannot contain skips,
errors or failures. Compiled-class inventory, JaCoCo sessions and report hashes are validated, and an independent JaCoCo
CLI regeneration must agree with Maven's evidence. Missing/stale/ambiguous coverage evidence blocks.

Changed-coverage **N/A is accepted only with trusted automated evidence of no executable changed lines**; it remains
reported as N/A, not 100% coverage. Mixed changes use the executable denominator; mapped non-instruction lines do not
force human approval. Missing ordinary source mappings, invented executable descriptor rows, unsafe paths and ambiguous
attribution remain errors. Deleted Java scope or pure removal-only hunks cannot be certified from head-only evidence and
fail conservatively. No per-case human N/A approval is required. Overall/security-critical gates still apply. A Java module
without executable overall coverage is not silently N/A; POM/resource-only applicability is explicit and checked.

Dependency trees are reconciled with the CycloneDX SBOM before license/OSV checks. Genuine SPDX OR permits one globally
approved alternative; AND requires all terms. Flat ambiguous metadata needs exact purl/SHA/license-ID upstream evidence,
not a new approval. OSV applies the highest attributable CVSS 3.1/4 base score: >=7 blocks, unscored/ambiguous findings
and scanner errors block. Gitleaks remains required and redacted. The runner's overall exit is 0 only when all applicable
gates pass or have evidenced N/A; failures/errors remain nonzero. N/A is identified separately in the log.

IntelliJ code style remains standard. **Required CI does not execute the uncleared Qodana image**; formatter execution is
optional and #9 is an independent security/update follow-up, not a 1.0 release blocker. Formatter-wrapper unit tests use a
fake formatter and do not pull/run that image. No clearance is implied by not executing it.

SonarQube is optional, defaults **off**, and is not a 1.0 prerequisite. Its main-only workflow retains explicit
`BASELINE_SONAR_MODE=off|advisory|required`. Advisory findings/setup outages are identified; required mode fails closed
on missing configuration, setup/scanner failure or a failed quality gate. Skipped analysis is never reported passed.
Project-scoped credentials are supplied only to the scanner, not Maven preparation. No PR Sonar service is required.

Applications may use classpath or JPMS; libraries are encouraged, not required, to use JPMS. Supported named-module
Surefire/Failsafe and encapsulation controls remain. PIT uses its approved classpath minion with business tests; only
`jpms-runtime`-tagged module-identity contract checks are excluded from that tool, **not** from the named JVM suites or
business/mutation scope. The Spring Boot 4.2 classpath AOT/native job builds and runs the real executable and an invalid
configuration control; no unsupported named-AOT/native matrix is imposed as a gate. Ebean #14 is independent.

#11 Maven Central validation/signatures/build-once promotion and #12 protected main with native required Actions checks,
independent fresh-context AI review and explicit owner review/merge remain release prerequisites. The owner verifies
the actual workflow and evidence, especially for changes to gate definitions; a check context is not a trust boundary. The old unconditional red rollout job is removed rather than manufacturing
release clearance. No repository protection, consumer repository, merge or release changes are made here. Adopt with a
reviewed full provider SHA under #12; never use `pull_request_target` or inherit release secrets for untrusted builds.

See [finalization report and pilot checklist](implementation-report-finalization.md), [coverage scope](coverage-experiment.md)
and [security checks](security-checks.md). Conventional literal Maven reactor/source layouts are supported; profile-declared
modules, nonliteral inventories and ambiguous mappings fail rather than receiving a fabricated result.
