# Spring Boot 4.2.0 current-stable compatibility review

**Policy/status update:** [PR #21 finalization and pilot checklist](implementation-report-finalization.md) is authoritative for the approved 1.0 scope. Earlier phases below retain historical evidence, not current blockers: applications may use classpath/JPMS; PIT classpath and classpath AOT/native are approved; Ebean and optional formatter/Sonar work do not block Baseline. Trusted automated non-executable coverage N/A needs no per-case human approval. #11/#12 remain release prerequisites.

Reviewed **2026-11-29**, continuing PR #21. This supersedes the earlier 4.0.10 compatibility conclusions for current
adoption decisions. **No JPMS exception is requested or granted while the current-release investigation is in progress.**
Historical logs are not evidence that a newly released tool has the same limitation.

## Official sources and migration review

Spring's [release announcement](https://spring.io/blog/2026/11/19/spring-boot-4-2-0-available-now),
[GitHub release](https://github.com/spring-projects/spring-boot/releases/tag/v4.2.0) (published 2026-11-19T22:00:24Z),
and [Central metadata](https://repo.maven.apache.org/maven2/org/springframework/boot/spring-boot-dependencies/maven-metadata.xml)
confirm **4.2.0** as the current stable release. The fixture now selects it; the shared parent still leaves the application
BOM/version consumer-controlled. No consumer repository is changed.

The official [upgrading guide](https://docs.spring.io/spring-boot/4.2/upgrading.html) requires reviewing every skipped
feature release. Both the [4.1 release notes](https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.1-Release-Notes)
and [4.2 release notes](https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.2-Release-Notes), including their
upgrade sections, were reviewed. A separate invented `4.2-Migration-Guide` URL is not substituted for those instructions;
the 4.0 migration guide is for 3.x-to-4.0 migrations, not the complete 4.0-to-4.2 path.

| Area | Reviewed upstream change | Relevance / action |
| --- | --- | --- |
| Removed/deprecated APIs | 4.0 deprecations removed; layertools removed in 4.1; RestTemplate/TestRestTemplate and Pulsar support deprecated in 4.2 | Minimal **non-web** fixture uses none of these APIs. Retain `-Werror`; no migrator dependency or suppression needed. |
| Configuration | Forwarded headers/Tomcat property migration, WebFlux multipart limits, Redis database handling, unsupported SSL options fail startup | Fixture has no proxy/web server/Redis/LDAP configuration. Real consumers and the separate database spike need their own review. |
| JDBC/JPA | 4.1 adds lazy JDBC connection fetching; deferred JPA bootstrap executor requirements change | Ebean is not JPA. Spring-managed DataSource and transaction behavior still require #14 regression; no ORM adoption inferred. |
| Tests | `skipTests` is not an AOT-test processing switch; Boot 4.2 manages JUnit 6.1.3 | Do not introduce test skips. Align the generic JUnit reference to stable 6.1.3 and rerun the same named tests/PIT controls. |
| Dependencies | Spring Framework 7.1.0; Logback 1.6.6; other BOM updates | Rebuild real fixtures, SBOM and license/OSV inventory; old hashes/approvals do not cover changed bytes. |
| Buildpacks | Ubuntu 26.04 default builder, mutable run-image default, Spring Cloud Bindings incompatibility | This probe uses Native Build Tools, not buildpacks. No image publication or speculative workaround introduced. |
| JPMS/AOT | No release-note promise establishes this fixture's named AOT/native execution | Retest actual named JVM, generated AOT startup and native executable identity rather than assuming either success or failure. |

[Boot 4.2 requirements](https://docs.spring.io/spring-boot/4.2/system-requirements.html) list Framework 7.1.0,
GraalVM Community 25 and Native Build Tools **1.1.18**. The published 4.2.0 BOM also pins 1.1.18; **1.1.20** is the newer
stable plugin selected for this investigation, not the version originally listed by Boot. Baseline's Java 25/Maven 4
minimums remain unchanged. No support-end date is invented; consult Spring's [project lifecycle](https://spring.io/projects/spring-boot).

## Current tool matrix

Central metadata was checked directly, and official release/source records were cross-checked where relevant. A metadata
`release` field may name a milestone/beta: filter stable versions rather than blindly upgrading to that field.

| Tool | Prior → current tested candidate | Verification / decision |
| --- | --- | --- |
| Spring Boot / Framework | 4.0.10 / 7.0.x → **4.2.0 / 7.1.0** | Official release above; BOM and runtime/effective-POM checks |
| JUnit | 6.0.3 → **6.1.3** | Current stable, also Boot 4.2's managed version; 6.2.0-M1 is not stable |
| PIT / JUnit plugin | **1.30.2 / 1.2.3**, unchanged | [PIT release](https://github.com/hcoles/pitest/releases/tag/1.30.2), [plugin metadata](https://repo.maven.apache.org/maven2/org/pitest/pitest-junit5-plugin/maven-metadata.xml); no newer published stable fix |
| Error Prone / NullAway / Lombok | **2.53.0 / 0.14.4 / 1.18.48**, unchanged | Current stable Central releases; compiler exports/opens and actual negatives retained |
| JaCoCo / Checkstyle | **0.8.16 / 14.4.0**, unchanged | Current stable Central releases |
| Compiler / Surefire / Failsafe | **3.16.0 / 3.6.1 / 3.6.1**, unchanged | Current stable; Compiler 4.0.0-beta-5 is not a stable replacement |
| Native Build Tools | New fixture-only **1.1.20** | [Official release 2026-11-27](https://github.com/graalvm/native-build-tools/releases/tag/1.1.20); plugin descriptor exposes classpath/classesDirectory, no dedicated module-path switch |
| GraalVM CE | Prior hosted 25.0.2 → **25.6.5.1+2.1**, Java 25.0.5.1 | [Official stable release 2026-11-24](https://github.com/graalvm/graalvm-ce-builds/releases/tag/graal-25.6.5.1); explicitly select the release rather than the action's older `jdk-*` lookup |
| CycloneDX / dependency tree | 2.9.1 / 3.9.0 → **2.9.3 / 3.11.0** | Current stable security-inventory tools; same completeness/license/error rules and regression tests |
| Maven / compiler target | **4.0.0-rc-7 / release 25**, unchanged | Owner-approved pinned reference/minimum; this continuation does not change the minimum or certify arbitrary future versions |

## Repeated compatibility controls

The verifiers read the selected fixture version instead of hard-coding a historical Boot goal. Before extracting runtime
dependencies they reject stale Boot archives, so an old 4.0 JAR cannot masquerade as 4.2 evidence.

- Local ordinary build: **40.08 s**; explicit-timestamp clean installs **36.83 / 35.58 s**, all five JARs identical,
  eight tests with no skips. Existing negative controls and final PIT outcome are recorded in the coordinated report.
- Local named JVM/encapsulation/Boot thin-versus-fat-JAR controls: **passed, 31.32 s**.
- Boot 4.2 AOT generation: **succeeded, 17.13 s**. Actual named AOT startup still fails with `ResolutionException`:
  generated application output contains `org.springframework.aop.framework`, already exported by `spring.aop`.
- Correctly configured PIT 1.30.2/JUnit plugin 1.2.3 with JUnit **6.1.3**: named Surefire test passes; PIT still fails
  the two named-production-module assertions before mutation (11.05 s). The first delegated attempt omitted
  `-Pbaseline-pitest`, so its missing-plugin diagnostic was **not** valid compatibility evidence. It was corrected,
  not treated as a new JUnit incompatibility. No tests/assertions were removed.
- Current hosted Native Build Tools 1.1.20 / GraalVM CE 25.6.5.1 built the actual Boot 4.2 classpath executable
  (144.05 s initially, **122.15 s on the full reviewed repeat**, including AOT/tool overhead), then **ran it successfully** and rejected an invalid-configuration negative.
  It reported `BASELINE_MODULE=null`, so the probe correctly remains failing for JPMS. A separate actual named native
  compilation failed on the same generated split framework packages. See [the full evidence](implementation-report-17-20.md).

## Native and Ebean scope

The [official Boot Maven AOT guide](https://docs.spring.io/spring-boot/4.2/maven-plugin/aot.html) describes a raw-classpath
Native Build Tools pipeline and the need for `classesDirectory` to avoid the repackaged JAR. The fixture-only diagnostic
profile follows that configuration with pinned plugin 1.1.20, a 2 GiB heap and two workers. It adds no shared native default.

`scripts/probe-boot-native.py` first runs ordinary `clean verify` **without skips**, then separately generates AOT and
attempts native compilation. `--mode named` supplies the actual module path; `--mode classpath` diagnoses the documented
Boot pipeline, which is now the default supported mode. Both run any produced executable and an invalid-configuration
negative. Approved classpath execution passes those controls without requiring named identity; explicitly selecting the
manual named mode still checks its narrower identity contract. Build/runtime logs are retained.

Issue **#14** uses Ebean ORM 17.2.0, not “Ebean 14”. A clean scratch copy of its standalone spike, changing only
Boot to 4.2.0, passed **three SQLite and three PostgreSQL Testcontainers JVM tests** (28.31 s wall), resolving Framework
7.1.0. Its own compiler/test-plugin/JUnit aggregate pins were not silently upgraded, it is not a Baseline-parent/JPMS
fixture, and its separate Boot 4.0.2 native evidence does not establish 4.2 **native** support. Coordinate the same 4.2/7.1/JUnit/native-tool versions for its DataSource, rollback, relationships,
enhancement, typed query and migration/native matrix. The sibling worktree remains untouched; no classpath result or
standalone Boot success is automatically credited to Ebean. #9/#12 and all quality/security gates remain active.
