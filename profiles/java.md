# Java profile
## Build (round 1)
1. Maven 4 after compatibility validation; Maven is backend default, Gradle allowed for Android or justified exceptions.
2. Java 25 exclusively.
3. Publish Maven artifacts to Maven Central.
4. Eclipse JDT formatter.
5. Four spaces.
6. Maximum 140 characters per line.
7. JSpecify and NullAway after compatibility validation.
8. All relevant compiler warnings are errors.
9. Lombok unrestricted.
10. Each project manages its own dependency versions; Baseline manages build tooling. Spring Boot BOM version remains consumer-controlled; validate parent design.
11. Aim for and verify byte-identical artifacts under defined build inputs.
12. Versioned Baseline releases with automated update PRs.
## Static analysis (round 2)
1. Spotless mandatory; violations fail build.
2. Checkstyle mandatory, complementary to Spotless.
3. SpotBugs and Find Security Bugs mandatory; relevant findings fail build.
4. Error Prone mandatory after compatibility validation.
5. PMD CPD only, for duplication detection.
6. ArchUnit mandatory where meaningful architecture boundaries exist.
7. Javadoc for public APIs and non-obvious contracts.
8. English code, comments and technical documentation.
9. No wildcard imports, including static imports.
10. Prefer records, pattern matching and modern Java features.
11. Preview features only with documented exception.
12. SLF4J, parameterized messages, no sensitive data.
13. Targeted suppressions with documented rationale only.
14. OpenRewrite on demand for migrations.
15. SonarQube mandatory additional quality gate.
Validate Maven 4, JDK 25, JDT, Lombok, Error Prone, NullAway, PIT and SonarQube together. Pin wrapper distribution and build plugin versions. Proposed generic and Spring Boot parents; validate BOM import and equivalent Boot build defaults without imposing application dependency versions.
