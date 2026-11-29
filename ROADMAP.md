# Roadmap
Accepted policy is complete; implementation is not.
1. Compatibility spike: Maven 4 / Java 25 / IntelliJ formatter / Lombok / Error Prone / NullAway / PIT / SonarQube. Record versions and unresolved gates.
2. Implement generic and Spring Boot Maven parents and test fixtures, including intentional failures and reproducibility. Add canonical Apache-2.0 license and repository baseline docs.
3. Implement security, CI/release workflows, conformance checks and agent templates. Validate permissions and SonarQube Community Build setup and modes; no silent bypass.
4. Pilot in a Java reference project, then pi-bridge with explicit approval; measure PR duration and fix false positives.
5. Publish Baseline 1.0.0 after human approval and Maven Central namespace/signing verification.
6. Integrate Sortghost with explicit approval; add validated web/container profiles and fixtures as needed.
No released configuration yet. No consumer repository or infrastructure changes authorized by this roadmap. Issues #17–#20 coordinate release timestamps, scoped compiler access, JPMS and minimum-only toolchain ranges; see docs/implementation-report-17-20.md. JPMS does not waive mutation, native or Ebean compatibility checks. Formatter/security #9 and protected rollout #12 remain active blockers.

Stage adoption: Java core first, then pilot and product work; defer Dependency-Track and additional technology profiles until needed. Test plain Java, Spring Boot, multi-module, Lombok, native and intentional failure/security fixtures as applicable. Implement the accepted round 8 Baseline IntelliJ code-style XML; validate pinned CLI/Docker execution and measure cold/warm CI performance. Defer custom slim distribution unless justified. Track CI timing, AI cost and review effort.
