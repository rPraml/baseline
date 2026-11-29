# Changelog

All notable changes will be documented here. This project has not released a version yet.

## Unreleased

- #24 supersedes the earlier candidate policies below: installed Maven 3.9+/Java 25, standard JaCoCo, normal Actions CI, isolated required IntelliJ formatting pending direct-use confirmation, advisory main SonarQube, and official Maven plugins for local Central preparation. Product vulnerability, secret and license checks remain blocking. No release or consumer changes.

- Prepare the three 0.1.0 Maven Central artifacts, including signed-bundle rehearsal, standalone consumer verification and separately approved USER_MANAGED staging. Document single-owner native repository protection and use the owner-configured secret names; nothing published or applied (#11, #12).

- Finalize PR #21 under the revised Java-pilot policy: optional application JPMS, recommended library JPMS, meaningful classpath PIT, supported classpath AOT/native runtime tests, trusted automated non-executable coverage N/A, and optional formatter/Sonar. Required CI no longer executes uncleared Qodana or an artificial release-clearance failure. #11/#12 remain release prerequisites; web/container profiles and independent Ebean work do not block the pilot.

- Continue PR #21 with the officially verified current Spring Boot 4.2.0 reference, JUnit 6.1.3 and current native/security-inventory tools. Retest named JVM, AOT and actual native execution before considering any JPMS exception; retain all gates and #9/#12 blockers.

- Coordinate #17–#20: explicit release timestamps, individually justified compiler JVM access, unbounded Java 25/Maven 4 minimums, and mandatory new-project JPMS policy with named Java/Boot fixtures. PIT named-runtime and Boot/native/Ebean compatibility remain blockers, not waived gates; see [evidence](docs/implementation-report-17-20.md).

- Extend the pinned official IntelliJ formatter wrapper and shared scheme to XML; format repository POMs and XML
  configuration, with semantic preservation checks and Java/XML negative and idempotence fixtures.

- Add pragmatic local Maven mode entrypoints and resource-only/missing-test consumer controls. Trusted clean-build
  evidence and security checks remain external follow-ups; local Maven success is not full Baseline Verify.

- Add Maven 4 / Java 25 generic and Spring Boot parent candidates, Checkstyle configuration, and isolated positive and
  negative reference fixtures. Not approved for release or consumer rollout; see [implementation report](docs/maven-parents.md).
