# Coordinated parent follow-up: #17, #18, #19, #20

Candidate implementation from merged main `9880b018` in a fresh worktree. **Not release/adoption ready.**
#19 has unresolved mutation and Boot/native/Ebean validation; this report requests owner decisions, not waivers.
Formatter/security #9 and protected rollout #12 remain active. No consumer changes, merge, deployment or publication.

## Decisions and implementation

### #17 — explicit release timestamps

Removed fixed `project.build.outputTimestamp` values from the shared parent, reactor, Checkstyle artifact and maintained
spike POMs. Normal local builds do not need a timestamp. The fixture verifier first builds ordinarily, verifies HEAD's
commit identity, obtains that commit's epoch timestamp, and explicitly passes the identical value to **two clean builds**.
It checks SHA-256 equality of all five config/fixture JARs, including Boot's repackaged JAR.

Release automation must bind this to the approved source commit and identical declared inputs (source, dependencies,
toolchain and environment); the local dirty-worktree compatibility test is not release provenance. For example:

```sh
commit=$(git rev-parse --verify HEAD^{commit})
timestamp=$(git show -s --format=%ct "$commit")
./mvnw -Dproject.build.outputTimestamp="$timestamp" clean verify
```

No timestamp-discovery plugin was added. Cross-platform/toolchain reproducibility is not certified. Build once, verify,
then promote/publish the **same artifacts without rebuilding**, with separate human release approval.

### #18 — compiler access

Investigated all ten exports and two opens individually using real forked Java 25 compilations, then checked Error Prone
source/bytecode for lazy paths. Removed `javac.comp`'s redundant export and `javac.code`'s unnecessary open; retained the
narrower `code` export and the reflection-required `comp` open. Every retained option has an adjacent XML rationale.
A direct Lombok/custom-processor modular compilation without Error Prone and **without any exports/opens** also passed.
These flags serve compiler tools, not named application modules. See [the individual matrix](compiler-access-investigation.md).

### #19 — JPMS mandate and compatibility

Canonical Java/architecture policy now requires technically feasible JPMS for all **new** libraries and applications,
including Boot. Existing projects are not forced to migrate. Demonstrated new-project exceptions need owner approval.

The parent no longer forces Surefire/Failsafe onto the classpath. Standard Enforcer `requireFilesExist`, activated by
conventional Java source-directory presence, requires an explicit descriptor. Existing-project staged adoption may
explicitly deactivate `baseline-jpms`; this is not a new-project waiver. Nonstandard/generated source layouts need equivalent
explicit enforcement. A descriptor alone does not prove compliance: named-runtime and classpath-fallback controls are mandatory.

Generic, processor, broken-processor, multi-module and Boot fixtures have explicit module names. Processor and checkout
packages were separated to avoid JPMS split packages. The generic exported annotation contract has `requires static transitive
org.jspecify`; compiler-only Lombok/processor requirements are static. Unit/integration tests assert production module names;
JaCoCo thresholds, lint, Error Prone, NullAway, processor failures and no-tests controls remain intact.

Boot's stable automatic modules require only a documented descriptor-local `requires-automatic` suppression, not a global lint
exclusion. Its application package is unexported and opened only to `spring.beans`, based on an actual reflective-access
negative. Failsafe uses the standard Boot `classesDirectory` configuration to avoid treating the fat JAR as a regular module.
A packaged thin-JAR `java --module` launch passes; the executable `java -jar` launch is explicitly detected as unnamed.

**Unresolved:** PIT's classpath minion fails the named-runtime assertions before mutation; the gate remains failing rather
than weakening tests or excluding them. Boot AOT plus modular native executable runtime and Ebean enhancement/module integration
are not established. The isolated native fixture's local build was blocked by full `/tmp`; hosted runtime evidence is required.
See [details and scoped owner decision requests](jpms-boot-native.md). No native or mutation exception is approved here.

### #20 — minimums without upper bounds

Enforcer uses `[25,)` and `[4.0.0-rc-7,)`. A literal `[4,)` would reject the approved Maven 4 release candidate under Maven's
ordering, so the approved RC remains the explicit lower bound. Compiler release stays `${maven.compiler.release}`, default 25,
and is consumer-overridable. Wrapper distribution/checksum and Java 25 LTS CI reference remain pinned as before.

`verify-toolchain-ranges.py` reads the actual POM ranges and uses Maven's own `VersionRange`/`DefaultArtifactVersion`, not a
custom comparator. It checks RC6/Maven 3 rejection, exact RC7 and Maven 4 GA/5/6 acceptance, Java 24 rejection and 25/26/30 acceptance.
It also runs the actual parent on reference Java/Maven and optionally an older JDK/Maven. Semantic acceptance of future versions
is **not** a compatibility certification. The actual Java 21 rejection passed. An actual Maven 3.9.9 attempt failed earlier in
model processing (JUnit dependency-management version resolution), not at Enforcer; no false minimum-rule pass is claimed.

## Reproduce and interpretation

```sh
export JAVA_HOME=/path/to/jdk25
export MAVEN_HOME=/path/to/apache-maven-4.0.0-rc-7
export TMPDIR=/path/to/writable-scratch
export JAVA_TOOL_OPTIONS="-Djava.io.tmpdir=$TMPDIR -XX:-UsePerfData"
python3 -B scripts/verify-fixtures.py --java "$JAVA_HOME/bin/java" --maven "$MAVEN_HOME/bin/mvn" \
  --repository /path/to/cache --work-dir "$TMPDIR" --keep-work
# The positive PIT blocker currently makes the overall verifier fail; later negatives still run.
python3 -B scripts/verify-jpms.py --java "$JAVA_HOME/bin/java" --maven "$MAVEN_HOME/bin/mvn" \
  --repository /path/to/cache --work-dir "$TMPDIR"
JAVA21_HOME=/path/to/jdk21 python3 -B scripts/verify-toolchain-ranges.py \
  --java "$JAVA_HOME/bin/java" --maven "$MAVEN_HOME/bin/mvn" --maven-home "$MAVEN_HOME" \
  --repository /path/to/cache --work-dir "$TMPDIR/ranges"
```

The fixture/JPMS verifiers use empty Maven settings with a caller-selected repository, no private credentials. Logs are
retained on failure (or success with `--keep-work`). The new hosted compatibility job repeats real builds and negative controls,
uploads logs, and does not use `continue-on-error`. A separate fresh-runner native build executes the isolated module. Existing
CI security, license, formatter, coverage, Sonar modes and deliberately blocked rollout-clearance job are unchanged.
These results are compatibility evidence, not full Baseline Verify or security/release clearance.

## Verification record

Reference: Zulu OpenJDK 25.0.5.1, Maven 4.0.0-rc-7, Linux. Measurements are host/cache-specific, not performance promises.

| Control | Local result / timing |
| --- | --- |
| Integrated modular reactor | Clean install passed, 31.5 s; Boot/generic named Surefire and Failsafe tests, no skipped tests |
| Ordinary timestamp-free build | Passed, 39.05 s |
| Explicit identical commit timestamp | Two clean installs, 36.38 s / 36.24 s; five JAR hashes identical |
| Existing negative controls | Raw/deprecated lint, ReferenceEquality, NullAway, Checkstyle, broken processor, JaCoCo all rejected with intended diagnostic |
| Installed parents / multi-module | Both consumers passed; named catalog/checkout and 80% module coverage passed; uncovered/no-tests controls rejected; resource-only scope N/A, not coverage pass |
| JPMS runtime controls | Passed, 17.51 s: named runtime, missing descriptor, classpath fallback, unexported API, unopened reflection, Boot thin/fat-JAR distinction |
| Compiler ablations | Twelve cases 69.5 s plus baseline; EP/NullAway negatives 6.3 s; Lombok-only modular compile passed without internal-access flags |
| Version ranges | Maven-native semantic controls and reference validate passed; actual Java 21 rejected; actual Maven 3 rejected before Enforcer (limitation above) |
| PIT positive | **FAIL** before mutation: two named-runtime assertions under the classpath minion; unchanged 75% threshold, no exclusions |
| PIT negative | Pending final repeat after harness was changed to exercise it even when positive fails |
| Isolated GraalVM local build/runtime | JVM named launch passed; native build failed immediately due full `/tmp`; no executable runtime claimed |
| Python/formatter/security tests | Final configured local and hosted results recorded below; missing prerequisites are not passes |
| Hosted CI | Pending PR run; #9/#12 rollout clearance must remain failing |
| Independent review | Pending fresh-context review and human approval |

## Work accounting and bounded attempts

Primary: `openai-codex/gpt-6.1-sol`, high reasoning, fresh session/worktree. Six bounded Luna tasks used
`openai-codex/gpt-6-luna` (catalog verified available; input/output $0.10/$0.50 per million, cached input $0.01).
Their reported combined cost was $0.05444704; overlapping wall durations were 115/258/378 s for the first wave and
97/113/368 s for the second. Catalog prices are estimates, not provider billing. Primary final usage/cost and total
elapsed time will be recorded at the final evidence snapshot.

Repairs were bounded: initial fixture integration exposed missing readability/export contracts and split packages;
Boot then exposed a genuine Failsafe fat-JAR selection issue (fixed with a standard configuration). Compiler ablations
were corroborated rather than repeatedly minimized blindly. Native attempts stopped after two subagent failures and
one primary immediate environment diagnostic; no unrelated temporary files were deleted. Maven 3's two unsuccessful
minimum-rule controls were reported as a model-resolution limitation instead of iterating further. PIT's demonstrated
classpath blocker was retained, not repaired by weakening assertions. No analysis modes or thresholds were lowered.
