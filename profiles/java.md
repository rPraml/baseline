# Java profile
## Build (round 1)
1. Maven 4 after compatibility validation; Maven is backend default, Gradle allowed for Android or justified exceptions.
2. Minimum Java 25; default compiler release 25, explicitly overridable by consumers. No artificial Java or Maven upper bounds. Java 25 LTS and the checksum-pinned Maven 4 wrapper remain the CI reference; accepting a newer version does not certify tool compatibility. The approved Maven 4.0.0-rc-7 is the current minimum until a newer minimum is owner-approved.
3. Publish Maven artifacts to Maven Central.
4. IntelliJ IDEA is the canonical Java formatter, using a versioned Baseline code-style XML.
5. Four spaces.
6. Maximum 140 characters per line.
7. JSpecify and NullAway after compatibility validation.
8. All relevant compiler warnings are errors.
9. Lombok unrestricted.
10. Each project manages its own dependency versions; Baseline manages build tooling. Spring Boot BOM version remains consumer-controlled; validate parent design. Reference fixtures prefer current stable releases after official migration/release-note review and real compatibility tests; milestone/beta metadata does not qualify as stable.
11. Release artifacts must be byte-identical for identical defined inputs, including an explicitly supplied, verified source Git commit timestamp (`-Dproject.build.outputTimestamp=<commit epoch seconds>`). Do not hard-code timestamps in shared POMs or add a plugin solely to discover them. Ordinary local builds need not be byte-identical; releases build once, verify and promote those exact artifacts.
12. Versioned Baseline releases with automated update PRs.
## Static analysis (round 2)
1. IntelliJ code style remains standard; CI formatter execution is optional. If an owner enables a cleared formatter check, violations fail that configured check. Eclipse JDT and Spotless are not the Java standard. Do not execute the uncleared Qodana image in required CI; #9 is a separate security/update follow-up, not a 1.0 release blocker.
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
15. SonarQube is optional, not a Baseline 1.0 prerequisite. Preserve owner-controlled off/advisory/required modes, default off; required mode fails closed.
Validate Maven 4, JDK 25, Lombok, Error Prone, NullAway and PIT together. Validate optional formatter/Sonar integration when enabled; they are not pilot or 1.0 prerequisites. Pin wrapper distribution and build plugin versions. Proposed generic and Spring Boot parents; validate BOM import and equivalent Boot build defaults without imposing application dependency versions.

## JPMS (owner decision #19, revised 2026-11-29)
- JPMS is optional for applications and recommended, not mandatory, for libraries. Preserve named-module tests for configurations that support them; do not reject approved classpath-based configurations.
- Where named modules are used, choose stable names, avoid split packages, export only API packages and use qualified opens only for demonstrated reflection needs. Prefer `requires static` for compile-time-only tools/annotations.
- PIT classpath execution is permitted; retain the >=75% mutation threshold and meaningful business tests. Classpath AOT/native pipelines are permitted. Any claimed native support requires tests of the actual executable runtime and negative controls. Report execution mode accurately; do not claim untested support.
- Ebean #14 is an independent optional experiment, not a Baseline 1.0 or PR #21 blocker. Scope compiler JVM exports/opens to requiring compiler tools (`-J`), never application modules; document retained options and revalidate on upgrades.

## Java code style (round 8)
- Four-space indentation, eight-space continuation indentation, 140-character right margin.
- Always use braces for if, for and while; methods are always multiline, including trivial methods.
- When wrapping method parameters, use one parameter per line; when wrapping method chains, put each chained call on its own line.
- Alphabetical imports, static imports in a separate final group; no wildcard imports, including static imports.
- Reformat existing line breaks according to canonical rules rather than preserving them.
- Formatter exceptions require documented justification. IntelliJ style remains the standard; formatter enforcement in CI is optional, and uncleared Qodana must not run in required CI.
- Use pinned IntelliJ version defaults for remaining settings. Verify actual formatter output with fixtures; enforce rules not reliably handled by formatter using minimal Checkstyle where feasible.

## Compatibility spike decisions (round 9)
- Retain Maven 4; validate a supported alternative Central upload of the same verified artifacts.
- Permit `-Xlint:all,-processing` only after positive and negative validation; retain `-Werror` and all other lint categories.
- Superseded: use official JetBrains container images for IntelliJ formatting, preferably directly with a versioned wrapper and style configuration. Evaluate Qodana JVM Community for check/write, offline operation, Java 25 compatibility and idempotence. Do not package the full IntelliJ distribution ourselves. Publish a derived image only after explicit redistribution rights and security clearance are established; pin official image digests and automate updates. If unsuitable, seek owner decision before choosing another distribution.
- SonarQube remains optional with explicit off/advisory/required modes; required mode fails closed and skipped analysis is never reported as passed.
- Enforce PR changed-code coverage >=90% and security-critical coverage >=95%. Trusted automated evidence may establish N/A only for demonstrably non-executable changes; no per-case human approval is required. Missing/stale evidence, ambiguous mapping, or uncovered executable code blocks. Same-commit main/nightly builds have no changed-line comparison.
- Update and triage security findings; only justified, scoped, expiring individual exceptions. Use the highest attributable CVSS 3.1/4 base score: 0–3.9 informational, 4.0–6.9 warning, >=7.0 blocking; unscored findings block pending documented manual assessment. Scanner errors block.
- Superseded by the owner-approved container update policy: do not pin individual APT packages by default. Follow profiles/web.md; keep the IntelliJ distribution version and SHA-256 pinned and automate update proposals.
