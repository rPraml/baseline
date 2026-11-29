# Maven parent implementation and verification

**Policy/status update:** [PR #21 finalization and pilot checklist](implementation-report-finalization.md) is authoritative for the approved 1.0 scope. Earlier phases below retain historical evidence, not current blockers: applications may use classpath/JPMS; PIT classpath and classpath AOT/native are approved; Ebean and optional formatter/Sonar work do not block Baseline. Trusted automated non-executable coverage N/A needs no per-case human approval. #11/#12 remain release prerequisites.

**Current follow-up:** [#17–#20 implementation and limitations](implementation-report-17-20.md) supersedes the original timestamp, exclusive-version and classpath-fixture descriptions below. Release timestamps are explicit; minimum-only ranges accept newer versions without certifying them. New Java/Boot fixtures are named modules. The supported classpath PIT/native pipelines are approved; named JVM fixtures remain tested. #9 is an independent follow-up, while #11/#12 remain release prerequisites. Historical verification records below describe PR #13, not the current branch.

Issue [#2](https://github.com/rPraml/baseline/issues/2), based on `main` after merged PR [#7](https://github.com/rPraml/baseline/pull/7).
This is a **candidate implementation for review**, not an approved release or consumer rollout. The original
verification below used `0.1.0-SNAPSHOT`. The [0.1.0 release runbook](release-central.md) covers the current coordinates
and the Maven 4 consumer POM/bundle checks; no artifact has been deployed or published.

## Artifacts and inheritance

- `dev.praml:baseline-parent`: Maven consumer model 4.0.0; Maven 4.0.0-rc-7 / Java 25 enforcer; pinned build plugins;
  `-Xlint:all,-processing` and `-Werror`; Error Prone and NullAway in explicit JSpecify `@NullMarked` scopes;
  extensible annotation-processor path; Checkstyle, JUnit/Surefire/Failsafe, JaCoCo 80% line and branch checks,
  explicitly supplied release output timestamp, optional JPMS fixtures without mandatory descriptor enforcement, and opt-in PIT profile with 75% threshold.
- `dev.praml:baseline-spring-boot-parent`: inherits the generic parent and manages the Boot Maven plugin version
  from consumer-required `spring-boot.version`. The consumer imports `spring-boot-dependencies` in its own
  dependencyManagement using that same property. This avoids Maven parent-model interpolation limitations and keeps
  both the BOM choice and application dependencies in the consumer POM.
- `dev.praml:baseline-checkstyle`: versioned minimal rules resource, consumed as a Checkstyle plugin dependency;
  enforces tested import ordering/separation, no wildcard imports, and 140-character maximum on main and test code.
- `fixtures/processor`: a positive custom annotation processor added by the consumer to the inherited processor paths;
  its generated API is compiled and tested. `fixtures/broken-processor` is a separate fail-closed control.
- `fixtures/generic-positive` and `fixtures/spring-boot-positive`: separate consumer examples. `fixtures/negative` holds
  source variants used only in isolated temporary projects; intentionally failing sources are not reactor modules.

Maven build tooling is managed in the parent, while runtime/application dependencies and the Spring Boot BOM remain
consumer-owned. The Boot consumer imports the BOM with its own `spring-boot.version`. JUnit, Lombok and JSpecify
versions are managed but are not added as application dependencies. The
narrow annotation-processing lint exception is the only accepted `-Xlint` exclusion; the compiler failure control
still checks raw types, deprecations, Error Prone, NullAway and a broken processor. Consumers extend processor paths
with `combine.children="append"`; compiler/plugin configuration merge behavior must be inspected before changing it.

`baseline.version` in the generic parent intentionally matches its published parent artifact version and the bundled
Checkstyle artifact version. Any release version update must update both together and verify the installed/deployed
parent POM resolution. This project-model relationship is not yet validated through a real Central publication.

## Reproduce

Prerequisites: JDK 25, Bash/POSIX tools, Python 3.11+, `curl`, `sha512sum`, `tar`, public Maven Central access, and
several GiB for the Boot graph and scratch Maven repository. The custom `./mvnw` bootstrap downloads Maven
4.0.0-rc-7 and checks the pinned SHA-512 from `.mvn/wrapper/maven-wrapper.properties`. From repository root:

```sh
./mvnw --version
./mvnw clean install
python3 -B scripts/verify-fixtures.py \
  --maven "$HOME/.cache/baseline-spike/apache-maven-4.0.0-rc-7/bin/mvn" \
  --java "$HOME/.cache/baseline-spike/zulu25.38.201-ca-jdk25.0.5.1-linux_x64/bin/java" \
  --repository "$HOME/.cache/baseline-parents-m2"
```

The verifier uses an empty temporary Maven settings file (no private mirror/credentials), a caller-specified local
repository, an ordinary reactor `clean install` without a timestamp override, then two clean installs with the same explicitly verified HEAD commit timestamp. It compares all five timestamped fixture/config JAR hashes byte-for-byte. It builds isolated installed-parent positive consumers, creates
external consumers for each negative control and asserts both the nonzero result and a diagnostic marker, then
checks Spring Boot's effective POM and PIT positive/negative fixtures. Scratch logs
are deleted on success and retained if any assertion fails. Maven writes `target/` under this checkout; these are
ignored build outputs. Maven bootstrap itself contacts Maven Central; the Qodana container formatter is separately
pinned and runs with no runtime network or token.

The successful fixture run demonstrates:

| Capability | Positive evidence | Negative control |
| --- | --- | --- |
| Generic consumer | Java 25 compile, Lombok generated getter, JUnit Jupiter, custom generated API, NullMarked code | raw type `[rawtypes]`, deprecated API `-Werror`, Error Prone `ReferenceEquality`, NullAway nullable return |
| Processor extensibility | Additional processor appended to inherited processor path and generated class used in a test | Processor throws a marked intentional error; compilation must fail |
| Spring Boot | Consumer sets `spring-boot.version=4.0.10`; `SpringBootVersion` runtime assertion and packaged executable | Effective-POM check asserts inherited plugins and consumer-selected BOM version |
| Checkstyle | Both positive consumers pass shared minimal rules on production/test sources | Wildcard-import control fails with `AvoidStarImport` |
| JaCoCo | Positive fixtures meet inherited 80% bundle line and branch thresholds | Weak test/control misses inherited coverage minimum |
| Reproducibility | Two clean reactor installs produce identical SHA-256 for all emitted fixture/config JARs | Any changed hash fails the verifier |

All failure fixtures are deliberately outside the default Maven reactor. The harness does not infer an expected failure
from an exit code alone. PIT is configured but is not run by `clean install`; the harness runs a targeted positive and
negative control. It must run on applicable production modules before release and in scheduled CI once #3 is implemented.

## Required gates that remain blocked/not implemented

- **Formatter:** the owner [accepted the unmodified official Qodana JVM Community image as the selected formatter](https://github.com/rPraml/baseline/pull/7), citing the vendor FAQ for Community use in open-source and proprietary projects. This is not independent legal confirmation of standalone `format.sh` scope or vendor support. Run entrypoint compatibility regression tests on every digest update; do not redistribute or derive an image. The wrapper is not yet a Maven gate and production security clearance remains blocked in #9/#3; no security waiver is implied.
- **Security and license clearance:** no current dependency lockfile/SBOM, OSV enforcement, license allowlist scan,
  complete transitive/native inventory, signatures, provenance, or release SBOM is asserted here. Maven dependencies
  and JDK/compiler toolchain are not all cleared by the compatibility spike. Resolve #3/#9 and unscored findings; no
  exceptions granted.
- **Coverage:** the parent retains JaCoCo's 80% line/branch limits and Surefire `failIfNoTests` for applicable Java
  modules. Standard JaCoCo can skip if execution data is missing; overriding `argLine` remains an owner-accepted local
  residual risk. Trusted required CI must use a clean build, prevent skips from counting as full Verify, and validate
  applicable reports (#3/#10). Changed-line 90% and security-critical 95% remain separate #10 requirements.
- **CI and analysis:** no workflows were added. Formatter security scopes, SonarQube post-merge-main/nightly,
  protected checks, PIT scheduling, action pinning, and trusted permissions belong to #3/#12. Missing analysis is
  not a pass. Main-only Sonar is not run on PRs.
- **Publisher:** Portal/manual bundle semantics, Maven 4 parent-model handling, namespace, real signatures and exact
  artifact provenance require #11. This test only installs artifacts locally; no deploy endpoint or credentials are
  used.
- **Compatibility breadth:** no production consumer, integration-test service, Native Image, cross-platform
  reproducibility, full Spring Boot defaults matrix, or supported Maven GA release has been validated. Maven 4.0.0-rc-7 remains a release candidate.

## Java and XML formatter cleanup

The official unmodified Qodana image and [shared IntelliJ scheme](../spikes/java25/style/baseline-java.xml) format
both Java and XML. The existing wrapper supports `check` and `write`; use a narrowly scoped directory because it
recurses into generated files. XML settings use four-space indentation, attribute wrapping and a 10,000-column XML
margin to avoid changing significant values; Java retains its existing 140-column setting. An initial XML format
with the default 140-column margin altered whitespace in a Maven compiler argument, so it was rejected before changes
were applied. The adjusted scheme and [regression probe](../spikes/java25/qodana_probe.py) preserve the long test
value. A separate mixed-content/whitespace control demonstrated that the IDE can alter significant text; this setting
is not a guarantee for arbitrary mixed-content XML or text exceeding the margin. Do not format such files without
semantic review.

All 20 tracked XML documents were formatted in scratch with the vendor CLI. DOM comparison against Git showed that
the 19 non-scheme documents retained element order, attributes, leaf values, nonblank text, comments, doctypes and
processing instructions; the scheme intentionally added XML settings. The formatter check accepted all 20 and a second
write preserved all 20 byte hashes. A deliberately misformatted XML negative exited 1 without changing its bytes;
write/check and idempotence then passed. The existing Java formatter positive/negative, repair, idempotence and
Checkstyle complement matrix also passed; a mixed Java/XML directory was rejected, repaired and stable on a second
write. The separate spike build passed 3 tests, 6/6 PIT mutants and its compiler/coverage negative controls, and the
changed-coverage fixture and 17 edge tests passed. The official image remains owner-selected, with security clearance
#9 open.

## PR #13 follow-up: coverage and nullness investigation

The external [multi-module consumer](../fixtures/multi-module/README.md) has a POM aggregator, two independent Java
modules and a consumer-managed dependency. Its positive clean verify and an under-covered module control were run with
the locally installed parent. The POM aggregator and the explicitly resource-only JAR have no executable code: coverage
is N/A, **not a coverage pass**. The resource-only fixture explicitly opts out of `failIfNoTests` only in its own POM;
its built classes directory is checked for class files. An untested Java module fails the inherited Surefire default.
Trusted CI must check the declared scope and cannot infer N/A from missing data, skipped compilation or missing tests.

[`scripts/probe-coverage-fail-open.py`](../scripts/probe-coverage-fail-open.py) uses disposable copies and deliberately
invokes invalid test configurations as diagnostics, never as quality-gate passes. On Maven 4 / Java 25: missing and
empty data with Surefire skipped failed the coverage threshold after Failsafe generated fresh partial data; invalid
bytes failed report generation; replaying stale valid data with Surefire skipped **incorrectly passed**; a clean build
with overridden `argLine` **incorrectly passed** while both JaCoCo report and check skipped. These observations do not
establish that every missing/empty data path fails: Failsafe did run in this particular fixture. A separate real run
with `-DskipTests verify` also passed using stale execution data. No fail-closed implementation is claimed; clean,
per-module test-session provenance, test-skip rejection, fresh data and independently verified applicability remain
the responsibility of trusted CI (#3/#10). The owner accepted local overrides/skips as residual risks, not as full
Baseline Verify. Mandatory CI must start from a clean build; no custom coverage plugin is introduced.

NullAway remains enabled through Error Prone in `OnlyNullMarked`/JSpecify mode. Consumers should place `@NullMarked` in
production package-info files (and each subpackage) or on each applicable type; generated production code must either
be marked by its generator or have its treatment reviewed explicitly. The actual marked nullable-return negative fails
with `NullAway`; the otherwise identical unmarked nullable-return control compiles, confirming that **an unmarked scope
is not checked**. Generated-code analysis has not been proven. No custom
nullness analysis framework is introduced. Review these scopes during adoption; trusted conformance checks belong to #3.

[`scripts/local_modes.py`](../scripts/local_modes.py) runs Fast (`test`), local Verify (`clean verify`), or local
Deep (`-Pbaseline-pitest clean verify`). Deep must target an applicable Java module with mutation targets. It prints
PASS/FAIL/ERROR for the Maven lifecycle and explicitly reports N/A/external blockers; Verify and Deep exit nonzero even
when Maven succeeds because full Baseline Verify remains unestablished. A successful Deep lifecycle does not by itself
prove PIT ran: inspect its report; a project without the profile may ignore it. Native/release checks are reported not
run, not N/A. A developer may intentionally skip tests or
coverage locally, but such runs are not full Baseline Verify. Run trusted CI clean, without skip flags or unintended
`argLine` overrides. Protected gate definitions and validation remain #3/#10.

## Verification record

This draft is not an adoption-ready implementation. `mvn verify` alone is **not** Baseline Verify: required
formatter, security and changed/security-critical coverage checks are not wired. JaCoCo's stock check can skip on
missing execution data (for example, an overridden test `argLine`); trusted CI must validate coverage applicability
and reports as part of a clean build, without representing missing data as a pass (#3/#10).
Do not interpret a green Maven result as full Verify. The following table records only the scopes exercised locally.

| Check | Result / evidence |
| --- | --- |
| Maven / JDK | Maven 4.0.0-rc-7, Azul 25.0.5.1; checksum-verified wrapper bootstrap |
| Reactor | Post-format online/offline clean installs passed, 7 unit/integration tests, zero skipped; local warm 33.84 s / 31.28 s |
| Consumer inheritance | Both parents successfully consumed by isolated offline generic and Boot copies; Boot 4.0.10 effective BOM/plugin and repackage execution checked. A separate multi-module consumer checks catalog-to-checkout inheritance and a failing coverage fixture. |
| Negative fixtures | Raw/deprecated lint, Error Prone, NullAway, Checkstyle, failing processor and reduced JaCoCo coverage rejected with diagnostic markers |
| Reproducibility | Five JARs byte-identical across two clean builds under the same local inputs; not cross-OS/JDK |
| PIT | Generic fixture 2/2 mutants killed; weak-test fixture failed the 75% gate |
| Formatter | 20 XML documents formatted and rechecked, second write byte-identical; XML negative check exited 1, repair and long-value/comment checks passed. Java positive/negative and idempotence matrix passed. Owner selected the official image; production security clearance remains #9. |
| Security/license/SBOM/OSV | **Not cleared; blockers above** |
| Trusted changed/security coverage, CI and Central | **Not implemented/validated; tracked follow-ups above** |
| Independent review | Fresh-context AI review identified missing-data fail-open, external-consumer, assertion and wrapper-lock gaps; addressed or retained as explicit blockers. Human review pending |
| Follow-up multi-module | External installed-parent catalog and checkout `clean verify` passed; an under-covered module failed both 80% limits. Fixture harness also exercises this case. |
| Follow-up coverage | Stale-data and overridden-argLine controls exposed local false passes; mandatory CI clean builds and trusted report validation are #3/#10. Resource-only N/A and an untested executable module are exercised separately. |
| Follow-up NullMarked | Actual NullAway negative in marked code fails; unmarked and generated scopes are not guaranteed covered. The custom prototype was removed per owner direction. |
| Local modes | Fast/Verify/Deep entrypoints added; their Maven lifecycle result is separate from full Baseline Verify. Five mode tests passed; targeted Deep Maven lifecycle passed, overall status remained incomplete. A first concurrent run collided with the fixture build; the sequential repeat passed. |
| Repairs and cost | Iterative fixes for POM interpolation, compiler fork, source layout, fixture assertions and wrapper bootstrap; AI cost not measured |
