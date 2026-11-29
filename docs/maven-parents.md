# Java 25 Maven parents

Install JDK 25 and Maven 3.9+. The Maven model is 4.0.0, not a Maven 4 runtime requirement. Current reference versions live in the POMs, not this guide.

- `dev.praml:baseline-parent:0.1.0`: strict javac, Error Prone, Lombok support, JSpecify/NullAway (mark packages/classes with `@NullMarked`), minimal Checkstyle, JUnit dependency management, Surefire, Failsafe and JaCoCo.
- `dev.praml:baseline-spring-boot-parent:0.1.0`: Java defaults plus Boot repackage configuration. Import your own Boot BOM, set the matching `spring-boot.version` and declare the Boot Maven plugin.
- `dev.praml:baseline-checkstyle:0.1.0`: Checkstyle rules resolved as a build-plugin dependency, not a product dependency.

After publication, point `<parent>` at the chosen coordinates with `<relativePath/>` for external resolution. See the [generic](../fixtures/generic-positive/pom.xml), [Boot](../fixtures/spring-boot-positive/pom.xml) and [multi-module](../fixtures/multi-module/pom.xml) fixtures. Add dependencies you actually use, including JUnit for tests; consumers own application dependency versions.

JaCoCo's per-module checks default to `jacoco.line.minimum=0.80` and `jacoco.branch.minimum=0.70`. Understand coverage scope before adjusting them under project policy. Keep forked tests and preserve `@{argLine}` if overriding Surefire/Failsafe's JVM arguments. Run a clean `verify` (or `install`) with tests enabled: JaCoCo itself skips checks if execution data is missing. Surefire fails if no tests run by default on code packaging; explicitly configure genuinely resource-only modules as in the fixture. No changed/critical diff evidence or PIT profile is installed.

The repository verifier builds installed consumers outside the checkout, checks the Boot repackage goal, and checks expected failures for compiler warnings, Error Prone, NullAway, Checkstyle, broken annotation processing, line/branch coverage and missing tests. Named-module JVM tests remain examples, not a consumer requirement. The native fixture tests the supported Boot classpath executable, not named-module AOT. See [historical compatibility evidence](implementation-report-finalization.md) and the [CI runbook](ci-candidate.md).
