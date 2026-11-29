# Multi-module external consumer

The standalone consumer parent resolves `dev.praml:baseline-parent:0.1.0-SNAPSHOT` from the local Maven repository (`relativePath` is empty), not from the Baseline checkout reactor. Its children inherit the consumer parent, the JUnit dependency (whose version is managed by Baseline), and all Baseline plugins and gates. The consumer manages the catalog version; checkout declares that dependency without a version and exercises the actual catalog code. Each Java module has its own explicit JPMS descriptor, named-module test assertion and coverage check. Catalog exports `dev.praml.fixture.multi`; checkout uses the distinct `dev.praml.fixture.checkout` package and requires the catalog module. Split packages are not permitted. The negative Java modules also have descriptors, so their failures exercise coverage/test gates rather than missing-module enforcement.

The `negative` profile adds an intentionally under-tested module. Its test passes, but its uncovered branch must fail the inherited per-module JaCoCo check. The `no-tests` profile adds an executable Java module without tests and must fail the inherited Surefire `failIfNoTests`. The normal build excludes both negative modules. The explicit resource-only module sets `failIfNoTests=false` locally because it has no executable code; its artifact is inspected for class files. Coverage for the POM aggregator and this resource-only JAR is N/A, not a pass. This fixture-specific classification does not automatically validate arbitrary consumers; trusted CI must protect classification (#3/#10).

From the repository root, with JDK 25, Maven 4.0.0-rc-7 and an already populated local repository (or omit `-o` to download dependencies), run:

```sh
export JAVA_HOME="$HOME/.cache/baseline-spike/zulu25.38.201-ca-jdk25.0.5.1-linux_x64"
export PATH="$JAVA_HOME/bin:$HOME/.cache/baseline-spike/apache-maven-4.0.0-rc-7/bin:$PATH"
export REPO="$HOME/.cache/baseline-parents-m2"
mvn -o -B -Dmaven.repo.local="$REPO" -f baseline-checkstyle/pom.xml install
mvn -o -B -Dmaven.repo.local="$REPO" -f baseline-parent/pom.xml install
mvn -o -B -Dmaven.repo.local="$REPO" -f fixtures/multi-module/pom.xml clean verify
```

The final command must succeed with tests and coverage checks in both Java modules. Run the negative case separately; assert both a nonzero exit and the specific JaCoCo failure rather than accepting an arbitrary build error:

```sh
if mvn -o -B -Dmaven.repo.local="$REPO" -f fixtures/multi-module/pom.xml -Pnegative clean verify > /tmp/baseline-multi-negative.log 2>&1; then
    echo 'Unexpected negative fixture success' >&2
    exit 1
fi
grep -F 'Rule violated for bundle uncovered' /tmp/baseline-multi-negative.log
grep -F 'Coverage checks have not been met' /tmp/baseline-multi-negative.log
```

This exercises the implemented Maven checks, not the separately required formatter, changed-code coverage, security, license, Sonar or mutation gates. JaCoCo checks each Java module, not aggregate coverage. Failsafe is inherited but these fixtures have no integration tests. The fixture harness runs both negative profiles and checks their intended diagnostics.
