# Changelog

All notable changes will be documented here. This project has not released a version yet.

## Unreleased

- Coordinate #17–#20: explicit release timestamps, individually justified compiler JVM access, unbounded Java 25/Maven 4 minimums, and mandatory new-project JPMS policy with named Java/Boot fixtures. PIT named-runtime and Boot/native/Ebean compatibility remain blockers, not waived gates; see [evidence](docs/implementation-report-17-20.md).

- Extend the pinned official IntelliJ formatter wrapper and shared scheme to XML; format repository POMs and XML
  configuration, with semantic preservation checks and Java/XML negative and idempotence fixtures.

- Add pragmatic local Maven mode entrypoints and resource-only/missing-test consumer controls. Trusted clean-build
  evidence and security checks remain external follow-ups; local Maven success is not full Baseline Verify.

- Add Maven 4 / Java 25 generic and Spring Boot parent candidates, Checkstyle configuration, and isolated positive and
  negative reference fixtures. Not approved for release or consumer rollout; see [implementation report](docs/maven-parents.md).
