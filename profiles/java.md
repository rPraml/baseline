# Java profile
## Build (round 1)
1. Maven 4 after compatibility validation; Maven is backend default, Gradle allowed for Android or justified exceptions.
2. Java 25 exclusively.
3. Publish Maven artifacts to Maven Central.
4. IntelliJ IDEA is the canonical Java formatter, using a versioned Baseline code-style XML.
5. Four spaces.
6. Maximum 140 characters per line.
7. JSpecify and NullAway after compatibility validation.
8. All relevant compiler warnings are errors.
9. Lombok unrestricted.
10. Each project manages its own dependency versions; Baseline manages build tooling. Spring Boot BOM version remains consumer-controlled; validate parent design.
11. Aim for and verify byte-identical artifacts under defined build inputs.
12. Versioned Baseline releases with automated update PRs.
## Static analysis (round 2)
1. IntelliJ formatting violations fail the applicable gate. Eclipse JDT and Spotless are not used for Java formatting. Use pinned IntelliJ CLI or Docker; initially Docker in CI. Validate Java 25 support, idempotence, failure detection and runtime. Optimize distribution only if measurements justify it.
2. Checkstyle limited to necessary non-overlapping conventions.
3. SpotBugs and Find Security Bugs removed.
4. Error Prone mandatory after compatibility validation.
5. PMD and CPD removed; SonarQube handles duplication detection.
6. ArchUnit mandatory where meaningful architecture boundaries exist.
7. Javadoc for public APIs and non-obvious contracts.
8. English code, comments and technical documentation.
9. No wildcard imports, including static imports.
10. Prefer records, pattern matching and modern Java features.
11. Preview features only with documented exception.
12. SLF4J, parameterized messages, no sensitive data.
13. Targeted suppressions with documented rationale only.
14. OpenRewrite on demand for migrations.
15. SonarQube central analysis, self-hosted Community Build initially; owner-controlled off/advisory/required modes.
Validate Maven 4, JDK 25, selected formatter, Lombok, Error Prone, NullAway, PIT and SonarQube together. Pin wrapper distribution and build plugin versions. Proposed generic and Spring Boot parents; validate BOM import and equivalent Boot build defaults without imposing application dependency versions.

## Java code style (round 8)
- Four-space indentation, eight-space continuation indentation, 140-character right margin.
- Always use braces for if, for and while; methods are always multiline, including trivial methods.
- When wrapping method parameters, use one parameter per line; when wrapping method chains, put each chained call on its own line.
- Alphabetical imports, static imports in a separate final group; no wildcard imports, including static imports.
- Reformat existing line breaks according to canonical rules rather than preserving them.
- Formatter exceptions require documented justification.
- Use pinned IntelliJ version defaults for remaining settings. Verify actual formatter output with fixtures; enforce rules not reliably handled by formatter using minimal Checkstyle where feasible.

## Compatibility spike decisions (round 9)
- Retain Maven 4; validate a supported alternative Central upload of the same verified artifacts.
- Permit `-Xlint:all,-processing` only after positive and negative validation; retain `-Werror` and all other lint categories.
- Superseded: use official JetBrains container images for IntelliJ formatting, preferably directly with a versioned wrapper and style configuration. Evaluate Qodana JVM Community for check/write, offline operation, Java 25 compatibility and idempotence. Do not package the full IntelliJ distribution ourselves. Publish a derived image only after explicit redistribution rights and security clearance are established; pin official image digests and automate updates. If unsuitable, seek owner decision before choosing another distribution.
- SonarQube Community Build: main-only post-merge and nightly analysis; no PR analysis or false pass for skipped analysis.
- Enforce PR changed-code coverage >=90% separately using JaCoCo and Git diff. PR N/A requires explicit justification and trusted human approval under #12; missing executable coverage is not N/A. Same-commit main/nightly builds have no changed-line comparison. Retain security-critical coverage >=95%.
- Update and triage security findings; only justified, scoped, expiring individual exceptions. Use the highest attributable CVSS 3.1/4 base score: 0–3.9 informational, 4.0–6.9 warning, >=7.0 blocking; unscored findings block pending documented manual assessment. Scanner errors block.
- Superseded by the owner-approved container update policy: do not pin individual APT packages by default. Follow profiles/web.md; keep the IntelliJ distribution version and SHA-256 pinned and automate update proposals.
