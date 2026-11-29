# PR #21 finalization and first Java pilot

Current policy: the owner's revised 2026-11-29 decisions in #3/#5/#6/#9/#10/#12/#14/#19, explicitly authorized in the
finalization request. This report supersedes earlier PR #21 blocking conclusions; their measurements remain historical
evidence. **Implementation CI is not release, repository-protection or consumer-change authorization.**

## Approved scope implemented

- Applications may use classpath or JPMS; libraries are encouraged, not required, to use JPMS. The mandatory descriptor
  Enforcer profile is removed; Java 25/Maven 4 minimum-only rules, compiler release 25 (overridable), pinned tools,
  Error Prone/NullAway/Lombok, warnings-as-errors and numeric gates remain.
- Supported named-module unit/integration and encapsulation fixtures remain. Runtime-identity-only checks are separate
  `jpms-runtime`-tagged suites run by Surefire/Failsafe. PIT alone excludes that mode-specific tag because its classpath
  minion is now explicitly permitted; **all business tests and production mutation targets remain**. Threshold stays 75%.
- Boot 4.2.0 classpath AOT/native is a supported pipeline. The existing probe runs ordinary verify without skip flags,
  builds and **executes** the native image and rejects invalid runtime configuration. Unnamed identity is no longer an
  artificial failure in the approved classpath mode. Optional/manual named probes retain accurate limitations, but no
  unsupported named-AOT/native or independent Ebean matrix blocks required CI.
- IntelliJ code style and complementary Checkstyle rules remain standard. Required CI no longer pulls/executes the
  uncleared Qodana image; formatter CI is optional and #9 is a separate follow-up, not a release blocker or waiver.
  Formatter-wrapper unit tests use a fake local tool, not that image. No Qodana image was run during finalization.
- Sonar is optional, defaults off and preserves off/advisory/required modes. Configured required mode fails closed for
  missing configuration, service/scanner errors or a failed gate; skipped analysis is never passed.
- Trusted changed-coverage N/A needs no per-case human approval. Fresh test/report/session/class inventory, exact Git
  and build binding, independent JaCoCo regeneration, unambiguous source attribution and required security checks remain.
  Pure evidenced non-executable changes are reported N/A; mixed changes use the executable denominator. Missing/stale/
  ambiguous mappings or uncovered executable lines block. Head-only evidence cannot certify deleted Java scope or pure
  removal-only hunks, so these currently fail conservatively instead of receiving unsupported N/A.
- Coverage stays **80% overall line/branch, 90% changed executable lines, 95% security-critical lines; PIT 75%**.
  Security scanner errors, unscored/ambiguous high-risk evidence, license policy and SBOM completeness still block.
- Required CI has no unconditional red release-clearance job. Main pushes verify; scheduled/manual main runs add PIT.
  PR validation exercises the same mutation path. The supported Boot native executable job remains. Web/container
  profile implementation is deferred until after the productive Java pilot; existing artifact security obligations remain.

## Verification

Reference versions remain Boot 4.2.0 / Framework 7.1.0 / JUnit 6.1.3, PIT 1.30.2/plugin 1.2.3, Native Build Tools 1.1.20,
GraalVM CE 25.6.5.1+2.1 (Java 25), and Maven 4.0.0-rc-7. Current version provenance/migration notes are in the
[4.2 review](spring-boot-4.2-migration.md); no further exploratory matrix was added.

| Check | Current finalization evidence |
| --- | --- |
| Ordinary reactor | Passed, 36.57 s; **12 unit/integration tests**, no skips, including named library/Boot contracts |
| Release timestamp reproducibility | Explicit verified commit timestamp; clean builds 38.08 / 35.63 s (second offline), **all five JAR hashes identical**; ordinary build needs no override |
| Compiler/quality negatives | Raw types, deprecated API, Error Prone, marked NullAway, Checkstyle, broken processor, under-coverage and no-tests rejected with intended diagnostics |
| Installed consumers / multi-module | Both installed parents and module coverage/test controls passed; resource-only applicability explicitly checked |
| Classpath PIT positive | **2/2 mutants killed**, meaningful business assertions preserved, unchanged 75% threshold |
| PIT negative | Weak assertion still rejected by the mutation threshold; not a different build error |
| Optional JPMS / classpath consumers | Named/encapsulation controls pass; separate descriptor-free consumer runs business unit/integration tests and coverage; selected named fixture rejects accidental forced-classpath execution (28.55 s combined) |
| Script regressions | **76 tests passed** (5.51 s): accepted N/A versus missing/stale/ambiguous/uncovered evidence, other-gate failure propagation, scanner/license controls, required-mode Sonar failures and no uncleared formatter in required workflows |
| Coverage edge regressions | **17 tests passed** (1.35 s) |
| Native runtime | Hosted supported-mode repeat passed: build 151.95 s, actual executable/context 0.02 s, invalid configuration rejected in 0.01 s. `BASELINE_MODULE=null` is accurately reported for the approved classpath pipeline. |
| Hosted implementation CI | **All five jobs green** in [run 46285412345](https://github.com/rPraml/baseline/actions/runs/46285412345), code `2c7b49b`. First Maven attempt hit Central HTTP 429 for BOM downloads; one documented failed-job infrastructure retry passed (87 s). No test, threshold or skip setting changed; successful initial jobs retained their evidence. |
| Independent review | Fresh-context Luna review found no blocking defect and independently ran all 76 script tests. Primary retained final gate/security decisions. **Human review/merge approval remains pending.** |

Local verifier logs are retained under the caller-selected scratch directory (`--keep-work`); production build inputs,
private settings and secrets were not introduced. `local_modes.py` remains explicitly Maven-only: it cannot certify
full Verify without CI evidence and reports INCOMPLETE, not a formatter/Sonar/release failure. Its missing required
CI measurements must not be called a full Verify pass.

## Genuine remaining prerequisites (not manufactured CI failures)

1. **#12 repository protection:** read-only API inspection during finalization found no repository rulesets (`[]`) and
   `main` branch protection returned HTTP 404 "Branch not protected". No protection setting was changed. Independent
   human review and owner-authorized trusted required checks/no agent bypass remain release prerequisites.
2. **#11 Central:** namespace, signing, Maven 4 published consumer-model semantics, metadata and exact USER_MANAGED
   bundle validation have not been certified. Local install/reproducibility is not live Central validation. No upload,
   publication, namespace/credential or release change was performed.
3. **Human approval / pilot scope:** PR review, merge/release approval and explicit approval to inspect/change pi-bridge
   are still required. No consumer repository was modified. #14, #9, optional Sonar and deferred #6 are not Baseline blockers.

Known supported-scope boundaries remain explicit: conventional literal Maven reactors/source roots and protected
applicability inventories, conservative handling of deletion-only Java changes, scoped JVM source coverage rather than
native-binary coverage/reproducibility. Unvalidated native Ebean or named Boot AOT combinations are not claimed supported.

## Exact next steps

### #11 — Maven Central validation, before #5 release

1. Owner confirms the publishing namespace for `dev.praml` and authorized identity; provision signing/API credentials
   only through approved secret handling, never in issue text/logs. Confirm human-approved release coordinates and version.
2. From the approved clean source commit, set its verified commit timestamp explicitly. Build once, run required Verify/
   Deep/native checks, generate SBOM and required source/Javadoc/metadata/signature artifacts, and retain their SHA-256
   manifest, source/tool versions and provenance. Update matching parent/Checkstyle release references consistently.
3. Validate the exact bundle locally: POM metadata, licenses/notices, SCM, parent/BOM and Checkstyle resource resolution,
   dependency/plugin versions and signatures. Test isolated generic and Boot consumers with Maven 4 using those exact
   parent/resource artifacts; do not substitute a rebuilt bundle or claim Central download validation from a local install.
4. **Request explicit owner authorization before any live upload.** Submit the same verified bytes using Portal
   `USER_MANAGED`; retain validation status/error evidence. Do not select automatic publication. Correct real validation
   failures in a reviewed source revision and repeat validation deliberately, not by silently editing verified artifacts.
5. Actual publication/tag/release and post-publication resolution tests require separate human authorization. Promote
   the verified artifacts without rebuilding. #11/#5 remain open until their live requirements are demonstrated.

### #12 — protected trusted enforcement, owner action only

1. Owner approves a ruleset/branch-protection plan and authorized independent reviewer(s); verify repository/plan
   capability and how changes to gate/workflow/policy definitions receive protected human review.
2. For this repository, require the observed check contexts: `java / Maven, coverage, SBOM and licenses`,
   `java / Gitleaks (redacted)`, `Parent compatibility and negative controls`, `Script regression tests`, and
   `Spring Boot native executable runtime` (native where support is claimed).
   Use exact observed check names, a reviewed full provider SHA and a protected base policy; do not require optional
   Qodana/Sonar checks or copy fixture-only critical-code classification into production.
3. Define an owner-controlled policy/bootstrap and build-input upgrade procedure before onboarding a consumer:
   normal mode intentionally rejects POM/wrapper/policy changes and reads policy from the protected base. Bind the
   approved bootstrap to an owner-reviewed source/policy SHA; do not use the fixture-only `candidate` flag as a consumer
   bypass or silently relax this check. Then enforce protected main, independent human approval, no agent bypass, least-privilege untrusted PR execution and
   protected release credentials. Configure only after explicit owner approval; this session makes **no** such changes.
4. Demonstrate a deliberately failing quality/security control blocks merging, an evidenced non-executable N/A is
   accepted, and missing/stale/ambiguous/uncovered evidence still blocks. Record enforcement and cold/warm CI timing.

### #4 — first productive pi-bridge pilot

1. After human review of PR #21 and confirmation of required infrastructure, obtain explicit owner approval for a named
   consumer branch and exact scope. Do not modify pi-bridge based solely on a Baseline CI pass.
2. In that authorized scope, read the consumer's own instructions/security rules and inventory Java/Maven versions,
   reactor/source layout, test suites, meaningful mutation targets, dependency/licenses and real security-critical paths.
   Decide applicability before onboarding; applications need not migrate to JPMS or Ebean.
3. Pin a human-approved Baseline release/provider SHA. If release prerequisites are not yet complete, obtain a specific
   owner decision for a provenance-bound candidate/local-install pilot; do not publish a workaround artifact. Configure
   trusted `.baseline/java.json` scope with real critical paths, never the reference `Service.java` classification.
4. Run Fast iteration, full trusted Verify, scheduled/pre-release mutation and applicable native runtime checks; compare
   positive/negative controls. Measure coverage/mutation, false positives, build cold/warm runtime, adoption effort and
   AI costs against the ten-minute CI goal. Fix implementation defects without gate reductions; report unsupported scope.
5. Present the minimal consumer PR and measurements for independent human approval. No production rollout, merge,
   release, publication, container/web expansion or protection changes are authorized by this checklist.

## Issue disposition after an approved merge

- **Ready to close with green hosted evidence:** #17, #18, #19, #20; implementation scope of #3 and #10.
- **Remain open:** #11 and #12 release prerequisites; #4 productive pilot and #5 release; #9 independent security/update
  work; #14 optional experiment; #6 deferred web/container implementation. Do not close these from fixture success.

## Work accounting

This is the same authorized session/worktree, not a new issue branch. Primary is `openai-codex/gpt-6.1-sol` (high reasoning).
Three bounded Luna tasks (`openai-codex/gpt-6-luna`) handled coverage, JPMS/PIT fixtures and canonical documentation;
primary integrated and reviewed them, corrected fixture restoration/XML-test details, and retains final security decisions.
Four Luna tasks/review reported **$0.03934978** total, overlapping initial wall durations 198/121/123 s plus 40 s independent review. One new aggregation-test mock needed
its policy inventory key; it was corrected without changing production gate behavior. No analysis mode or unrelated
threshold was relaxed. At 16:50 UTC (~29.5 minutes into finalization), steering-only primary usage was 62,880 input /
61,406 output / 12,594,560 cached-input tokens, reported catalog estimate **$3.69152200**; combined snapshot
**$3.73087178** before final reporting turns. Provider billing, runner billing and exact shared-primary per-issue
allocations are unavailable. One hosted Central HTTP 429 infrastructure retry is recorded separately from code repairs.
A final documentation/readiness CI repeat will be linked in the PR completion comment; it does not authorize release.
