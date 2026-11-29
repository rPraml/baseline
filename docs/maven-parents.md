# Maven parent implementation and verification

Issue [#2](https://github.com/rPraml/baseline/issues/2), based on `main` after merged PR [#7](https://github.com/rPraml/baseline/pull/7).
This is a **candidate implementation for review**, not an approved release or consumer rollout. Coordinates are
versioned at `0.1.0-SNAPSHOT` for fixtures; no artifact was deployed or published.

## Artifacts and inheritance

- `dev.praml:baseline-parent`: Maven consumer model 4.0.0; Maven 4.0.0-rc-7 / Java 25 enforcer; pinned build plugins;
  `-Xlint:all,-processing` and `-Werror`; Error Prone and NullAway in explicit JSpecify `@NullMarked` scopes;
  extensible annotation-processor path; Checkstyle, JUnit/Surefire/Failsafe, JaCoCo 80% line and branch checks,
  reproducible output timestamp, and opt-in PIT profile with 75% threshold.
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
repository, a successful online reactor `clean install`, then a second **offline clean install**. It compares all five
produced fixture/config JAR hashes byte-for-byte. It builds isolated installed-parent positive consumers, creates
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
- **Coverage:** JaCoCo's 80% line/branch check is inherited but **fails open when execution data is missing**;
  this must be made fail-closed for applicable source modules before adoption. The separate changed-line checker is
  available from the spike, but trusted build/report binding and CI enforcement for the 90% changed-line gate remain #10/#3. The
  95% security-critical scope is not defined or enforced; no `N/A` is silently reported as pass.
- **CI and analysis:** no workflows were added. Formatter security scopes, SonarQube post-merge-main/nightly,
  protected checks, PIT scheduling, action pinning, and trusted permissions belong to #3/#12. Missing analysis is
  not a pass. Main-only Sonar is not run on PRs.
- **Publisher:** Portal/manual bundle semantics, Maven 4 parent-model handling, namespace, real signatures and exact
  artifact provenance require #11. This test only installs artifacts locally; no deploy endpoint or credentials are
  used.
- **Compatibility breadth:** no production consumer, integration-test service, Native Image, cross-platform
  reproducibility, full Spring Boot defaults matrix, or supported Maven GA release has been validated. Maven 4.0.0-rc-7 remains a release candidate.

## PR #13 follow-up: coverage and nullness investigation

The external [multi-module consumer](../fixtures/multi-module/README.md) has a POM aggregator, two independent Java
modules and a consumer-managed dependency. Its positive clean verify and an under-covered module control were run with
the locally installed parent. The aggregator has no executable code: its JaCoCo report/check is not applicable, **not a
coverage pass**. An ordinary JAR with no executable production code still needs an explicit, verified classification;
it must not be inferred merely from missing `jacoco.exec`, skipped compilation, an empty report or a missing test.
This classification and fail-closed enforcement are not yet implemented.

[`scripts/probe-coverage-fail-open.py`](../scripts/probe-coverage-fail-open.py) uses disposable copies and deliberately
invokes invalid test configurations as diagnostics, never as quality-gate passes. On Maven 4 / Java 25: missing and
empty data with Surefire skipped failed the coverage threshold after Failsafe generated fresh partial data; invalid
bytes failed report generation; replaying stale valid data with Surefire skipped **incorrectly passed**; a clean build
with overridden `argLine` **incorrectly passed** while both JaCoCo report and check skipped. These observations do not
establish that every missing/empty data path fails: Failsafe did run in this particular fixture. A separate real run
with `-DskipTests verify` also passed using stale execution data. No fail-closed implementation is claimed; clean,
per-module test-session provenance, test-skip rejection, fresh data and independently verified applicability remain
mandatory before adoption. Findings are local #2 blockers, distinct from trusted changed/security-critical coverage #10.

The standalone [NullMarked processor prototype](../baseline-nullness/README.md) and its javac/Maven controls expose the
missing-scope problem. It is **not integrated** into the parent: no claim is made that NullAway cannot silently lose
coverage yet. The prototype additionally rejects `@NullUnmarked`; this is a proposed conservative rule, not a new policy
or an approved exception mechanism. Processor order, generated sources, omitted/disabled processing, Lombok and
NullAway integration need further real consumer negative controls and independent review before any binding.

Fast remains targeted local compile/test; the existing fixture verifier exercises partial local Verify and a PIT control.
No complete fail-closed local Verify or Deep entrypoint is implemented yet; even a future local Maven Verify is not
full Baseline Verify (formatter/security/trusted coverage and external checks remain separate). Do not label these
partial commands as required-gate passes.

## Verification record

This draft is not an adoption-ready implementation. `mvn verify` alone is **not** Baseline Verify: required
formatter, security and changed/security-critical coverage checks are not wired. In particular, JaCoCo's stock
`check` can skip on missing execution data (for example, an overridden test `argLine`); a protected fail-closed
missing-data check and explicit non-applicable-module handling are required before the parent can be used as a gate.
Do not interpret a green Maven result as full Verify. The following table records only the scopes exercised locally.

| Check | Result / evidence |
| --- | --- |
| Maven / JDK | Maven 4.0.0-rc-7, Azul 25.0.5.1; checksum-verified wrapper bootstrap |
| Reactor | Online and offline clean installs passed, 7 unit/integration tests, zero skipped; local warm 32.85 s / 31.51 s |
| Consumer inheritance | Both parents successfully consumed by isolated offline generic and Boot copies; Boot 4.0.10 effective BOM/plugin and repackage execution checked. A separate multi-module consumer checks catalog-to-checkout inheritance and a failing coverage fixture. |
| Negative fixtures | Raw/deprecated lint, Error Prone, NullAway, Checkstyle, failing processor and reduced JaCoCo coverage rejected with diagnostic markers |
| Reproducibility | Five JARs byte-identical across two clean builds under the same local inputs; not cross-OS/JDK |
| PIT | Generic fixture 2/2 mutants killed; weak-test fixture failed the 75% gate |
| Formatter | Official-image check accepted 11 source files and one generated file after write; owner selected the official image, without independently confirming legal scope or vendor support; production security clearance remains #9 |
| Security/license/SBOM/OSV | **Not cleared; blockers above** |
| Trusted changed/security coverage, CI and Central | **Not implemented/validated; tracked follow-ups above** |
| Independent review | Fresh-context AI review identified missing-data fail-open, external-consumer, assertion and wrapper-lock gaps; addressed or retained as explicit blockers. Human review pending |
| Follow-up multi-module | External installed-parent catalog and checkout `clean verify` passed; an under-covered module failed both 80% limits. Fixture harness also exercises this case. |
| Follow-up coverage | Stale-data and overridden-argLine negative controls exposed false passes; missing/empty controls failed threshold with fresh partial integration-test data; corrupt data failed report generation. Fail-closed gate remains unimplemented. |
| Follow-up NullMarked | Standalone JDK 25 javac and Maven prototype tests passed for marked/missing/fake/nested/generated cases; not wired into parent, and cannot prove NullAway execution. |
| Repairs and cost | Iterative fixes for POM interpolation, compiler fork, source layout, fixture assertions and wrapper bootstrap; AI cost not measured |
