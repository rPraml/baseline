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

## JPMS (owner decision #19)
- All new Java libraries and executable applications, including Spring Boot, must use explicit `module-info.java` and actual named-module execution where technically feasible. Existing projects are not subject to forced migration.
- Choose stable module names, avoid split packages, export only API packages, and use qualified opens only for demonstrated reflection needs. Prefer `requires static` for compile-time-only tools/annotations; use transitive readability where exported API contracts require it. Automatic third-party modules are permitted after compatibility validation; document their stable names and any narrowly justified diagnostic suppression on the descriptor, not a global lint exclusion.
- Surefire and Failsafe use their standard module-path detection. Assert production classes' named-module identity at runtime and include negative classpath-fallback/encapsulation controls; compiling a descriptor is insufficient. A Boot executable `java -jar` launch is classpath fallback, not JPMS compliance; provide a tested thin-JAR module-path launch instead.
- The candidate parent uses standard Enforcer `requireFilesExist` in the file-activated `baseline-jpms` profile for conventional `src/main/java` projects. Existing projects may explicitly deactivate this profile during staged adoption (`-P!baseline-jpms`); this is not authorization for new projects to opt out. Nonstandard/generated source layouts need equivalent explicit descriptor enforcement and runtime controls. POM/resource-only artifacts are not executable Java modules.
- Exceptions require a demonstrated technical blocker, documented scope and owner approval. Tool-specific classpath execution (including mutation/AOT/native tooling) must be reported distinctly; do not silently disable gates, weaken assertions, add blanket opens or claim native support without executable runtime tests. Coordinate Ebean enhancement/native validation with #14; current stable-release retests and remaining blockers are in [the coordinated report](../docs/implementation-report-17-20.md).
- Scope compiler JVM exports/opens to requiring compiler tools (`-J`), never to application modules. Document each retained option in the POM and revalidate on JDK/compiler-tool upgrades.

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
