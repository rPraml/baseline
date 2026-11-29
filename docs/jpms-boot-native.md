# JPMS / Spring Boot / Native Image compatibility: #19

> Historical evidence. [Current standards](../STANDARDS.md) supersede these policies and commands. The previous implementation is available at [the pre-#24 revision](https://github.com/rPraml/baseline/tree/fcacba0f0082134c1473f9a99ad767f52e23ee21).

**Policy/status update:** [PR #21 finalization and pilot checklist](implementation-report-finalization.md) is authoritative for the approved 1.0 scope. Earlier phases below retain historical evidence, not current blockers: applications may use classpath/JPMS; PIT classpath and classpath AOT/native are approved; Ebean and optional formatter/Sonar work do not block Baseline. Trusted automated non-executable coverage N/A needs no per-case human approval. #11/#12 remain release prerequisites.

**Current continuation:** [Spring Boot 4.2 migration/current-tool review](spring-boot-4.2-migration.md) and
[updated implementation evidence](implementation-report-17-20.md). The 4.0.10 results below are historical.
The earlier exception requests are deferred/withdrawn pending current stable-release JVM/AOT/native/PIT retests;
no exception is being introduced. Boot 4.2 named JVM execution passes locally; its named AOT startup still exhibits
split framework packages. Native executable and full gate results must be read from the updated record, not inferred.

## Demonstrated JVM behavior

- Java 25.0.5.1 / Maven 4.0.0-rc-7 compile explicit generic, processor and multi-module descriptors with
  Lombok 1.18.48, Error Prone 2.53.0 and NullAway 0.14.4. Generic Surefire **and Failsafe** tests assert the
  production `Service` class's module name. Catalog and checkout use distinct packages to avoid a split package.
- Spring Boot 4.0.10 / Spring Framework 7 automatic modules compile and run on the module path. The descriptor
  narrowly suppresses `requires-automatic`, an inherent diagnostic for these third-party automatic modules;
  every other lint category and `-Werror` remains enabled. No application package is exported.
- Boot unit and integration tests assert `dev.praml.fixtures.boot`. Failsafe otherwise selects the repackaged
  fat JAR, whose nested classes are not a normal module: the Boot parent's standard `classesDirectory` setting
  uses the output directory, without switching tests to the classpath.
- The packaged **thin JAR** (`.jar.original`, copied to a `.jar` filename for the module finder), plus extracted
  runtime dependencies on the module path, starts and reports `BASELINE_MODULE=dev.praml.fixtures.boot`.
  `--add-modules ALL-MODULE-PATH` resolves automatic runtime dependencies (including the logging implementation).
  This resolves modules; it grants no reflective opens. The runtime control starts and closes the real Spring context.
- The repackaged executable **fat JAR** starts with `java -jar` but reports `BASELINE_MODULE=null`. This is a
  demonstrated classpath fallback, **not** JPMS compliance. No exception for new JVM applications is needed merely
  because Boot's convenient executable format is classpath-based: the tested thin-JAR launch is available.
- Qualified-open ablation: the baseline plus individual omissions of `spring.core` and `spring.context` opens
  all started (1.12–1.18 s); omitting `spring.beans` failed (1.21 s) with `BeanUtils`/`BeanInstantiationException`/
  `IllegalAccessException`. Only `opens dev.praml.boot to spring.beans` remains. No blanket opens or `open module`.

Repeat after a reactor install:

```sh
python3 scripts/verify-jpms.py --java "$JAVA_HOME/bin/java" --maven /path/to/maven4/bin/mvn \
  --repository /path/to/local-maven-cache --work-dir /path/to/scratch
```

It verifies packaged Boot named/fat-JAR launches, missing-descriptor rejection, a Surefire classpath-fallback
negative, and independent unexported-API/unopened-reflection controls. These controls supplement, not replace,
Maven tests and coverage checks.

## PIT: demonstrated blocker, approval requested

PIT 1.30.2 / JUnit 5 plugin 1.2.3 discovers the same tests but executes them through its classpath minion.
The generic production module identity is then null. The named-runtime assertions pass under Surefire/Failsafe
but fail in PIT **before mutation**, producing `2 tests did not pass without mutation`.
No assertions, tests, mutation thresholds or required workflows have been removed to conceal this failure.

**Historical request, deferred during the current-release retest:** approve a narrowly scoped classpath-only execution exception for PIT while retaining
mandatory named-module JVM tests and the unchanged mutation threshold, or require a demonstrated supported named-module
mutation solution/tool upgrade. The current PR does not grant either exception or release/adoption clearance.
The weak-assertion PIT negative is still exercised separately; a negative failing correctly cannot make the positive pass.

## Boot AOT: demonstrated split-package blocker

A scratch `clean compile spring-boot:4.0.10:process-aot` succeeds (13.15 s), but it generates and compiles classes into
framework-owned packages such as `org.springframework.aop.framework` and `org.springframework.context.event` in the
application output. Launching those outputs with `-Dspring.aot.enabled=true --module-path ... --module ...` fails
before main with `java.lang.module.ResolutionException`: the application contains a package also exported by `spring.aop`.
This is a real JPMS split-package restriction, **not** merely a compiler-warning or missing-opens issue.

Reproduce after the normal reactor build with `scripts/probe-boot-aot-jpms.py` using the same `--java`, `--maven`,
`--repository` and `--work-dir` arguments as the JPMS verifier. It retains generation/runtime logs and returns nonzero
on the demonstrated blocker; the hosted job does not suppress that result. No automatic patch-module rewriting,
framework package relocation or custom plugin is proposed.

**Historical request, deferred during the current-release retest:** a scoped Boot AOT/native classpath-pipeline exception while retaining mandatory named
JVM execution, or defer native Boot adoption pending a supported modular AOT solution. A successful generation task
is not named-module or native runtime compatibility. Actual Boot native executable behavior still needs validation;
this evidence alone does not authorize an exception or establish that all possible integrations are impossible.

## Native Image control and limits

`spikes/jpms-native/` is a dependency-free explicit module. Its script runs it through the JDK module launcher,
then uses GraalVM's `native-image --module-path ... --module ...`, and finally runs the executable, requiring both
`Module.isNamed()` and the exact module name. This intentionally does **not** stand in for Boot or Ebean runtime tests.

Local JDK module execution passed with `BASELINE_MODULE=dev.praml.jpmsnative`. GraalVM CE
25.6.5.1+2.1 (Native Image 25.0.5.1) was located read-only in an existing shared installation. Two bounded subagent
attempts and a primary diagnostic with both Java and driver/build temp options exited immediately (under one second
for the diagnostic) with `no space left on device`. `/tmp` was 100% full, while disk-backed scratch had about 55 GiB
free. No native executable was produced or run locally; this is an **environment blocker**, not a demonstrated JPMS
technical incompatibility. Unrelated files were not deleted. Hosted CI runs the isolated build/runtime control on a
fresh runner. The first hosted run passed with GraalVM CE 25.0.2+10.1: 41.2 s image generation and actual executable
output `BASELINE_MODULE=dev.praml.jpmsnative`. This resolves the minimal native compatibility question, not the Boot AOT
split-package blocker; see the coordinated report for links.

```sh
export JAVA_HOME=/path/to/jdk25
export GRAALVM_HOME=/path/to/graalvm-ce25
export TMPDIR=/path/to/disk-backed-scratch
bash spikes/jpms-native/run.sh
```

The script uses an empty scratch output, a 2 GiB heap and two build threads. The explicit temporary-directory Native
Image option is scoped and marked experimental. No default toolchain, release configuration or consumer was changed.

**Not established:** modular Boot native compilation and actual Boot native runtime. Boot AOT's generated split-package
failure is demonstrated above; successful JVM module tests or a minimal native executable do not establish Boot/native
compatibility. No global defaults, approved native-project exception or blanket reflection metadata have been added.

## Coordination with #14 / PR #15

The read-only Ebean spike records separate classpath/native evidence for Ebean 17.2.0, Ebean Migration 14.3.0,
Boot 4.0.2 and GraalVM CE 25, including SQLite and PostgreSQL CRUD/query/transaction/migration executable tests.
It contains **no explicit JPMS descriptors** and cannot establish enhancement/reflection under named modules.
Its remaining relationship, dirty-tracking, metadata and security limitations still apply.

Phase 2 of #14 must test parent inheritance, explicit module names, entity/query-bean generation, enhancement ordering
with JaCoCo and PIT, qualified entity opens and actual modular/native runtime. This PR changes neither that worktree
nor Ebean/consumer defaults. **Owner coordination requested:** keep that named-module matrix in #14's Phase 2 scope;
no Ebean or Boot/native exception is inferred from the existing classpath spike. #9 and #12 remain active.
