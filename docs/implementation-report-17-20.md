# Coordinated parent follow-up: #17, #18, #19, #20

> Historical evidence. [Current standards](../STANDARDS.md) supersede these policies and commands. The previous implementation is available at [the pre-#24 revision](https://github.com/rPraml/baseline/tree/fcacba0f0082134c1473f9a99ad767f52e23ee21).

**Policy/status update:** [PR #21 finalization and pilot checklist](implementation-report-finalization.md) is authoritative for the approved 1.0 scope. Earlier phases below retain historical evidence, not current blockers: applications may use classpath/JPMS; PIT classpath and classpath AOT/native are approved; Ebean and optional formatter/Sonar work do not block Baseline. Trusted automated non-executable coverage N/A needs no per-case human approval. #11/#12 remain release prerequisites.

## Current steering continuation: Spring Boot 4.2.0 (2026-11-29)

The owner requested current stable-release retests **before** any JPMS exception request. Earlier exception requests
below are historical and deferred/withdrawn; no exception or gate waiver is introduced. See the
[official migration review and current tool matrix](spring-boot-4.2-migration.md). Boot reference/BOM/plugin is now 4.2.0
with Framework 7.1.0; generic JUnit is 6.1.3. PIT 1.30.2/plugin 1.2.3, Error Prone, NullAway, Lombok and JaCoCo were checked
against current upstream releases and remain current. Native Build Tools 1.1.20 and GraalVM CE 25.6.5.1 are the current
stable native test candidates. Security-inventory plugins advance to CycloneDX 2.9.3 and Dependency Plugin 3.11.0 without
changing any policy or threshold. The shared Boot parent still does not impose an application BOM version.

Local current-release controls: ordinary reactor build 40.08 s; two explicit-timestamp clean installs 36.83/35.58 s,
five JARs identical and eight tests, no skips. Named-module JVM/Boot/encapsulation controls passed (31.32 s). Boot 4.2
AOT generation passed (17.13 s), but actual named AOT startup still fails with generated split framework packages.
PIT with JUnit 6.1.3 and the correctly enabled plugin profile still fails the named assertions before mutation
(11.05 s); no newer stable PIT/plugin exists. The initial delegated missing-plugin result was an invocation error,
not a JUnit incompatibility. Configured Python regression: 69 tests passed (7.76 s).

### Current-release hosted and coordination evidence

[Hosted run 46280864815](https://github.com/rPraml/baseline/actions/runs/46280864815) tested Boot 4.2.0,
JUnit 6.1.3, GraalVM CE **25.6.5.1+2.1 / Java 25.0.5.1** and Native Build Tools **1.1.20**:

| Control | Actual result |
| --- | --- |
| Ordinary / reproducible reactor | 58.03 s ordinary; 45.06 / 43.89 s explicit-timestamp clean builds (second offline), five JARs identical; eight tests, no skips |
| Original positive/negative gates | Installed generic/Boot consumers, modular multi-module, lint, Error Prone, NullAway, processor, Checkstyle, coverage and no-tests controls all behaved as intended |
| Named JVM / packaged Boot / encapsulation | Passed in 21.62 s; executable fat JAR remains explicitly unnamed |
| Boot 4.2 AOT / named AOT startup | Generation passed in 11.70 s; named startup failed with generated Spring split-package `ResolutionException` |
| Current PIT / JUnit 6.1.3 | Same named assertions fail before mutation; weak-test negative still rejected by unchanged 75% gate |
| Named Boot native input | Ordinary named verify passed (11.51 s), AOT generation passed (4.09 s); actual `native-image --module-path --module` failed on split framework packages in 0.51 s; no named executable produced |
| Standard Boot native executable | Ordinary verify passed (11.10 s); Native Build Tools build succeeded in 144.05 s, image generation 2m16s; executable **ran successfully** in 0.02 s, starting/closing the real context; invalid banner-mode configuration failed in 0.01 s with the intended diagnostic |
| Native identity | Executable printed **`BASELINE_MODULE=null`**. The diagnostic remains failing for JPMS, not a passing exception. No native-runtime success is misrepresented as named-module success. |
| Isolated named native control | Current GraalVM built and executed the dependency-free explicit module successfully; this still does not certify Boot's AOT integration |
| Security / license | Initial CI correctly blocked new Logback 1.6.6 ambiguous flat license metadata. Exact JAR SHA-256 and immutable upstream OR license headers were verified; evidence entries added for the globally approved EPL-2.0 alternative, **no waiver or allowlist change**. Local regenerated inventory (52 dependencies/eight modules, 58 listed components), 51 external licenses and OSV listed scope then passed. Hosted evidence repeat passed its inventory/license/OSV scopes; the separate trusted N/A coverage hold remains. |
| Python / formatter / secrets | First hosted run passed 69 script + 17 coverage tests, official formatter compatibility and Gitleaks. Final local configured run after new license-data negative: **70 script tests (5.70 s) + 17 coverage tests (1.25 s)** passed. |

Current Boot 4.2 qualified-open ablation was also repeated: with `opens ... to spring.beans`, startup passed (1.15 s);
without it, BeanUtils failed with `IllegalAccessException` (1.09 s). No broader opens were introduced.
The fixture-only native diagnostic has **no skip flags**, runs ordinary verify before separate AOT/native goals, runs
any produced executable and its invalid-configuration negative, and rejects unnamed execution as JPMS compliance.
Native binaries have not been certified reproducible across clean builds/platforms; release/native clearance remains open.

For **#14**, a scratch copy of the clean Ebean spike at `cbf6dafca8b2177dd1419180c5932dd64f81dc14` changed only its
Boot property from 4.0.2 to 4.2.0. Standard `clean verify` passed **six JVM tests**, zero failures/errors/skips:
three SQLite and three PostgreSQL 17.6 Testcontainers integration tests; Maven 26.524 s / wall 28.310 s.
The resolved Framework was 7.1.0 and runtime Boot 4.2.0. Ebean ORM/enhancer/query beans remained 17.2.0.
This standalone spike retains its own older compiler/test-plugin/JUnit aggregate pins, has no descriptor and does not
inherit full Baseline gates. It establishes only those JVM scenarios—not current Ebean named/native compatibility,
migration/native matrix completion or adoption clearance. Its worktree and all consumer repositories remain unchanged.
Coordination findings were posted to #14; Phase 2 still needs the named/enhancement/native matrix.

### Completed current-code hosted repeat

[Run 46281743237](https://github.com/rPraml/baseline/actions/runs/46281743237), code revision `7493c11`, repeated the full
current matrix after hash-bound license evidence was added. **70 script + 17 coverage tests**, Gitleaks, formatter and
isolated named native execution passed. Ordinary reactor 43.14 s; explicit-timestamp clean builds 27.94 / 26.80 s
(second offline), five JARs identical and eight tests without skips. Named JVM/Boot controls passed in 13.93 s;
AOT generation passed in 8.66 s, while named startup still failed with a generated split-package error. Current PIT
positive remained failing before mutation and the weak-test negative was rejected.

The named Boot native attempt repeated the same split-package build failure (0.52 s). Standard Boot native build
succeeded in **122.15 s**, actual executable startup/context passed (0.02 s), and invalid-configuration negative failed
as intended (0.01 s). The executable again reported an unnamed module, so native JPMS remained blocked—not waived.
CycloneDX inventory, all 51 external licenses and OSV listed scope passed, with the exact new Logback evidence verified.
Independent JaCoCo numeric gates passed (changed 6/6, security-critical 4/4); **41 non-executable changed lines retained
exit 3 / trusted N/A hold under #12**. The rollout-clearance job still failed for #9/#12. Overall CI is correctly
non-green for unresolved JPMS/approval requirements, not an unexpected evidence error. No exception is requested or applied.

### Continuation review, accounting and limits

Five bounded Luna tasks/reviews used `openai-codex/gpt-6-luna`: migration/source review 74 s, PIT investigation 164 s,
native-profile investigation 185 s, independent regression review 40 s, Ebean coordination 82 s (first three overlapped).
Their reported combined catalog estimate was **$0.03630110**. Primary remains `openai-codex/gpt-6.1-sol`, high reasoning,
in this continuing session/worktree. At 16:01 UTC (~24 minutes into steering), recorded steering-only primary usage was
82,873 input / 42,644 output / 9,570,944 cached-input tokens, estimated **$2.27717500**; combined snapshot **$2.31347610**,
excluding later reporting turns. Provider billing and exact shared-primary issue allocation are unavailable.

Repairs stayed bounded: the delegated PIT invocation omitted the configured profile and was corrected before drawing a
compatibility conclusion; one scratch Ebean empty-settings error was corrected. Native profile config was checked against
actual upstream plugin parameters before use. Current GraalVM's official action release selector worked; no custom installer,
source relocation or reflection workaround was adopted. Local full `/tmp` did not justify cleanup of unrelated files;
actual native tests ran on fresh hosted runners. The first CI license failure received hash-bound factual license evidence,
not a gate waiver. Independent review ran 69 configured tests; its concern about negative diagnostic wording was resolved
by the **actual native invalid-configuration output**, retaining the strict marker rather than accepting any nonzero exit.
Primary reviewed upstream license terms and actual hashes; human review remains mandatory. #9/#12 and all gates remain active.

The records below describe the earlier implementation and must not be read as current-version certification.

Candidate implementation from merged main `9880b018` in a fresh worktree. **Not release/adoption ready.**
#19 has unresolved mutation and Boot/native/Ebean validation; this report requests owner decisions, not waivers.
Formatter/security #9 and protected rollout #12 remain active. No consumer changes, merge, deployment or publication.

## Decisions and implementation

### #17 — explicit release timestamps

Removed fixed `project.build.outputTimestamp` values from the shared parent, reactor, Checkstyle artifact and maintained
spike POMs. Normal local builds do not need a timestamp. The fixture verifier first builds ordinarily, verifies HEAD's
commit identity, obtains that commit's epoch timestamp, and explicitly passes the identical value to **two clean builds**.
It checks SHA-256 equality of all five config/fixture JARs, including Boot's repackaged JAR. The second explicit-timestamp build runs offline.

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

[ADR 001](adr-001-jpms.md) records the decision and rejected alternatives. Canonical Java/architecture policy now requires technically feasible JPMS for all **new** libraries and applications,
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
than weakening tests or excluding them. Boot AOT generation succeeds but named AOT runtime fails on generated split framework packages; modular Boot native
executable runtime and Ebean enhancement/module integration are not established. The isolated native fixture's local build was blocked by full `/tmp`; hosted runtime evidence is required.
See [details and scoped owner decision requests](jpms-boot-native.md). No native or mutation exception is approved here.

### #20 — minimums without upper bounds

Enforcer uses `[25,)` and `[4.0.0-rc-7,)`. A literal `[4,)` would reject the approved Maven 4 release candidate under Maven's
ordering, so the approved RC remains the explicit lower bound. Compiler release stays `${maven.compiler.release}`, default 25,
and is consumer-overridable. Wrapper distribution/checksum and Java 25 LTS CI reference remain pinned as before.

`verify-toolchain-ranges.py` reads the actual POM ranges and uses Maven's own `VersionRange`/`DefaultArtifactVersion`, not a
custom comparator. It checks RC6/Maven 3 rejection, exact RC7 and Maven 4 GA/5/6 acceptance, Java 24 rejection and 25/26/30 acceptance.
It also runs the actual parent on reference Java/Maven and optionally an older JDK/Maven. A separate scratch control demonstrated existing-project profile deactivation (3.70 s), default missing-descriptor rejection (2.66 s), and an explicit consumer compiler-release 24 override on JDK 25 with clean verify (12.26 s). This changes the target, not the minimum build JDK. Semantic acceptance of future versions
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
| Ordinary timestamp-free build | Final repeat passed, 38.95 s |
| Explicit identical commit timestamp | Final repeat: two clean installs, 37.71 s / 37.52 s; eight tests, five JAR hashes identical; commit timestamp explicitly 1795961783 for verified `9880b018f2e5` |
| Existing negative controls | Raw/deprecated lint, ReferenceEquality, NullAway, Checkstyle, broken processor, JaCoCo all rejected with intended diagnostic |
| Installed parents / multi-module | Both consumers passed; named catalog/checkout and 80% module coverage passed; uncovered/no-tests controls rejected; resource-only scope N/A, not coverage pass |
| JPMS runtime controls | Final repeat passed, 17.59 s: named runtime, missing descriptor, classpath fallback, unexported API, unopened reflection, Boot thin/fat-JAR distinction |
| Compiler ablations | Twelve cases 69.5 s plus baseline; EP/NullAway negatives 6.3 s; Lombok-only modular compile passed without internal-access flags |
| Version ranges | Maven-native semantic controls and reference validate passed; actual Java 21 rejected; actual Maven 3 rejected before Enforcer (limitation above) |
| PIT positive | **FAIL** before mutation: two named-runtime assertions under the classpath minion; unchanged 75% threshold, no exclusions |
| PIT negative | Passed: weak assertion failed the unchanged 75% threshold even though named PIT positive remained failing. Full fixture run 283 s, overall exit 1 (correctly not green). |
| Isolated GraalVM local build/runtime | Local JVM named launch passed; local native driver blocked by full `/tmp`. **Hosted GraalVM CE 25.0.2+10.1 built in 41.2 s and the executable printed the exact named module; successful runtime demonstrated**, not Boot/native certification. |
| Python/formatter/security tests | Final configured run: 65 script tests passed (5.30 s), 17 coverage tests passed (1.47 s); official formatter left all 55 Java/XML inputs unchanged. First unconfigured test attempt lacked license-expression (not a pass); hash-pinned dependencies/scorer were then provisioned as CI does. Security clearance remains external. |
| Hosted CI | [First run 46275311263](https://github.com/rPraml/baseline/actions/runs/46275311263), 4m09s: native build/runtime, 62 script tests + 17 coverage tests, Gitleaks and formatter passed. Compatibility reproduced PIT failure while later JPMS/range controls passed; ordinary/explicit-timestamp builds were reproducible on Temurin. Maven/evidence failed on missing `module-info.java` JaCoCo mapping (addressed below); rollout clearance deliberately failed for #9/#12. [Second full code run 46275838495](https://github.com/rPraml/baseline/actions/runs/46275838495) completed in 5m04s; detailed results below. |
| Independent review | Fresh-context Luna review completed (57 s); its wrapper-path finding was rejected against the actual custom `mvnw` source and direct `lib/maven-artifact` filesystem check. No code change needed. The reviewer did not load the supplied Python prerequisite environment, so its partial suite is not the clean configured run above. Primary reviewed gates/credentials; human approval pending. |

### Coverage compatibility discovered by hosted CI

JaCoCo deliberately emits no executable source mapping for a root `module-info.java`. The first hosted run failed closed
on that missing mapping. The follow-up treats **only** a source-root descriptor's changed lines as non-executable and
retains the existing trusted **N/A hold**, never a coverage pass. Fabricated executable rows for a descriptor, nested
`module-info.java` and missing ordinary Java mappings are still errors. Fresh successful compilation remains responsible
for Java syntax, and compiled-class inventory/independent JaCoCo regeneration remain unchanged. Added sources also exposed
an existing deletion-diff attempt against Git's nonexistent zero old-object ID; additions now skip only that deletion
inspection, not changed coverage. Positive/missing/uncovered new-source and descriptor controls were added. No denominator,
threshold, security scope or #12 approval rule was weakened.

### Final code-run evidence (193ff7d)

[Hosted run 46275838495](https://github.com/rPraml/baseline/actions/runs/46275838495) completed with the expected **non-green** result:

- 65 script tests and 17 coverage tests, Gitleaks and official IntelliJ compatibility checks passed.
- GraalVM CE 25.0.2+10.1 built the isolated named module in 55.8 s and **ran the native executable** with the expected module identity.
- Ordinary reactor build 46.59 s; explicit-timestamp clean builds 34.05 s / 33.26 s (second offline), five JARs identical, eight tests with no skips.
- All original lint/processor/coverage/no-tests controls, installed parents, multi-module tests and weak-test PIT negative passed their intended assertions. Named JVM/Boot runtime controls passed in 16.29 s; Maven-native version checks passed.
- PIT positive still failed before mutation. Boot AOT generation succeeded in 9.45 s, but named AOT startup failed with the demonstrated split-package `ResolutionException`. Compatibility logs were uploaded; neither failure was suppressed.
- Independent JaCoCo evidence and all overall 80% gates passed; changed executable lines were 6/6 and security-critical lines 4/4. **41 non-executable changed lines retain the trusted N/A hold**, exiting 3 under #12—not a coverage approval.
- CycloneDX inventory reconciled 52 resolved dependencies across eight modules (58 listed components); license checks passed for 51 external components and OSV reported zero non-blocking findings in the listed scope. This is not toolchain/container/release clearance.
- The deliberate rollout-clearance job still failed for #9/#12. Main-only Sonar, production adoption and releases remain outside this PR's approval.

## Work accounting and bounded attempts

Primary: `openai-codex/gpt-6.1-sol`, high reasoning, fresh session/worktree. Six bounded implementation/investigation tasks and two fresh-context reviews used
`openai-codex/gpt-6-luna` (catalog verified available; input/output $0.10/$0.50 per million, cached input $0.01).
The six investigation tasks' combined reported cost was $0.05444704; reviews added $0.00520474 and $0.00270598 (total $0.06235776); overlapping wall durations were 115/258/378 s for the first wave and
97/113/368 s for the second. Catalog prices are estimates, not provider billing. At 15:05 UTC (~47 minutes elapsed), the primary session recorded 137,712 input / 61,479 output / 8,797,696 cached-input
tokens and estimated catalog cost $1.76998360; combined recorded estimate $1.83234136 before final documentation/reporting turns.
Provider billing and exact primary per-issue allocations are unavailable. Luna task attribution: #17 $0.00634482 / 368 s;
#18 $0.01372518 / 378 s; #20 $0.00511696 / 113 s; #19 investigations/reviews $0.03717080 / overlapping 115, 258, 97, 57 and 26 s.
The final read-only review found no new concrete defects and independently ran all 65 configured script tests successfully
(5.17 s). Primary retained responsibility for the final gate/security decisions; human review remains mandatory.

Repairs were bounded: initial fixture integration exposed missing readability/export contracts and split packages;
Boot then exposed a genuine Failsafe fat-JAR selection issue (fixed with a standard configuration). Compiler ablations
were corroborated rather than repeatedly minimized blindly. Native attempts stopped after two subagent failures and
one primary immediate environment diagnostic; no unrelated temporary files were deleted. Maven 3's two unsuccessful
minimum-rule controls were reported as a model-resolution limitation instead of iterating further. PIT's demonstrated
classpath blocker was retained, not repaired by weakening assertions. No analysis modes or thresholds were lowered.
