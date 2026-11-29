# Maven 4 / Java 25 compatibility spike

> Historical evidence. [Current standards](../../STANDARDS.md) supersede these policies and commands. The previous implementation is available at [the pre-#24 revision](https://github.com/rPraml/baseline/tree/fcacba0f0082134c1473f9a99ad767f52e23ee21).

Evidence for [issue #1](https://github.com/rPraml/baseline/issues/1), not a reusable parent, release or Baseline gate.
The [official JetBrains container strategy](../../profiles/java.md#compatibility-spike-decisions-round-9) at
main `6ae1e6d` supersedes self-packaging. The [Qodana formatter probe](qodana/README.md) exercised the unmodified,
digest-pinned vendor image; the [self-packaged experiment](image/README.md) is historical only. The formatter,
release path and security findings are **not cleared for rollout**. No gate, consumer, workflow or infrastructure
was changed.

| Round 9 workstream | Result |
| --- | --- |
| Lombok 1.18.48 / JDK 25 | `-Xlint:all,-processing` with `-Werror`; positive build and negative compiler/processor controls. |
| [Maven Central](central/README.md) | Documented Portal bundle/API with `USER_MANAGED`; real Maven 4 artifacts, exact-byte checks and local mock upload only. No live validation or publication. |
| [Official formatter image](qodana/README.md) | Owner-selected Qodana JVM Community `2026.3` amd64 with the shipped IntelliJ formatter: offline Java/XML check/write and idempotence passed. No Dockerfile; standalone support/license are not independently confirmed and security clearance remains #9. |
| [Security triage](security/README.md) | Official-image scan: 666 rows, 253 at CVSS ≥7, 44 unscored. Not cleared; no exception. Earlier self-package scans are historical comparisons only. |
| [Changed-code coverage](coverage/README.md) | JaCoCo + Git diff: 100% passed; 50% failed despite the overall coverage gate passing. Does not replace security-critical coverage ≥95%. |
| SonarQube Community Build | Main only after merge and nightly. Not run on PRs; absence is not approval. |

## Reproduce Java builds and historical controls on Linux x86-64

For current formatter reproduction follow [the Qodana guide](qodana/README.md); it requires no IDE archive or
Docker build. The mounted-archive formatter commands below reproduce the historical compatibility baseline only.

Use Bash, Python 3.11+, curl, GNU tar/coreutils and a local Docker Engine on a trusted test host. Allow network access to
Maven Central, the download hosts, Docker Hub and Debian mirrors. No private Maven repositories, publishing credentials
or SonarQube account are needed. Allow several GiB of disk (IDE archive and install alone use about 4.5 GiB), free RAM
for SonarQube with Elasticsearch, and normal [Sonar host prerequisites](https://docs.sonarsource.com/sonarqube-community-build/setup-and-upgrade/installation-requirements/overview).
Docker access is privileged on the host; do not run this probe on an untrusted shared runner. Run as a non-root user
from a credential-free shell. Keep raw logs local; they can contain absolute paths and test-environment details.

From the repository root, download and verify the exact tool distributions in a fresh workspace. This is a spike
bootstrap, not a replacement for a checksum-pinned Maven Wrapper in the future parent/consumer fixtures.

```bash
set -e
spike="$PWD/spikes/java25"
work=$(mktemp -d "$HOME/baseline-java25.XXXXXXXX")
cd "$work"

maven=apache-maven-4.0.0-rc-7
jdk=zulu25.38.201-ca-jdk25.0.5.1-linux_x64
idea=ideaIC-2025.2.6.5
curl --fail --location --silent --show-error -o "$maven-bin.tar.gz" \
  "https://repo.maven.apache.org/maven2/org/apache/maven/apache-maven/4.0.0-rc-7/$maven-bin.tar.gz"
printf '%s  %s\n' \
  17b886c0ffb7ec225e514afa8179b3143d855d196cfbb4607ece6272a9b4f51501a389438ab6841b393a4b1391a1b714f07f450daba1951f53f732b400338184 \
  "$maven-bin.tar.gz" | sha512sum --check -
curl --fail --location --silent --show-error -o "$jdk.tar.gz" "https://cdn.azul.com/zulu/bin/$jdk.tar.gz"
printf '%s  %s\n' fc7a3d9396b443134666b9cf7cd946b532dc1781f5350c725849ac50d16a7198 \
  "$jdk.tar.gz" | sha256sum --check -
time curl --fail --location --silent --show-error -o "$idea.tar.gz" "https://download.jetbrains.com/idea/$idea.tar.gz"
time sha256sum --check - <<< "4f8b6d9da2a46b781da03dfaff2f4cd97b3eadf09c374fe5f6d3fbece05f3171  $idea.tar.gz"
tar xf "$maven-bin.tar.gz"
tar xf "$jdk.tar.gz"
mkdir idea
time tar xf "$idea.tar.gz" --strip-components=1 -C idea

time docker build --no-cache -t baseline-java25-formatter:idea-2025.2.6.5 "$spike/style"
python3 "$spike/probe.py" build "$work/build" --maven-home "$work/$maven" --java-home "$work/$jdk"
python3 "$spike/probe.py" style "$work/style" --maven-home "$work/$maven" --java-home "$work/$jdk" \
  --idea-home "$work/idea"
python3 "$spike/probe.py" sonar "$work/sonar" --maven-home "$work/$maven" --java-home "$work/$jdk"
```

The harness writes logs, reports, fixture copies and separate Maven caches under the specified **new** output directories.
It checks exit codes and diagnostic markers, so unrelated failures cannot count as expected rejections. A probe exit of
zero means the experimental assertions held; it does **not** mean strict policy passed. The Sonar suite starts a fresh,
loopback-only, digest-pinned server with embedded H2 and temporary data, rotates its default admin password, uses a
project-scoped analysis token (never passed on the command line) and removes its container and anonymous volumes. Allow Docker
to pull that image separately if download time should not affect the experiment. Maven uses an explicit minimal
process environment, empty settings and a separate dependency cache.

## Build and analysis results

| Component | Exercised version | Evidence and limits |
| --- | --- | --- |
| Maven / JDK | Maven **4.0.0-rc-7** / Zulu **25.0.5.1+2-LTS** (25.38+201-CA) | Real `clean verify`; compiles JEP 513 flexible constructor bodies and switch patterns with `--release 25`, class-file major 69, no preview. Maven is still a release candidate. |
| Compiler / Lombok | Compiler plugin **3.16.0** / Lombok **1.18.48** | Explicit annotation processor, forked javac; JUnit invokes generated constructor and getter. Strict `-Xlint:all -Werror` fails on `[processing] No processor claimed…`; the strict run also emitted a Lombok `sun.misc.Unsafe` deprecation warning. |
| Error Prone | **2.53.0** | Runs with the same javac and Lombok, pinned compiler JPMS exports/opens. String reference equality fails with `[ReferenceEquality]`. |
| JSpecify / NullAway | **1.0.0 / 0.14.4** | `JSpecifyMode` in `@NullMarked` scope, positive guarded nullable input; returning a nullable value from a non-null method fails with `[NullAway]`. Not evidence of package-wide null marking or compatibility with every Lombok feature. |
| Checkstyle | Maven plugin **3.6.0** / engine **14.4.0** | Runs in `validate` for main and test. Parses the Java 25 fixture. Import ordering, separation, wildcard import and hard margin violations fail with the expected check IDs. |
| JUnit / Surefire | Jupiter **6.0.3** / Surefire **3.6.1** | Three tests discover and run; no test skips. No integration or native test matrix in this spike. |
| JaCoCo | **0.8.16** | Line **8/8**, branch **6/6**; reduced-test fixture fails both 80% checks (reported 0.12 line, 0.33 branch). These are JaCoCo's counters, including its standard generated-code filtering, not all source or changed-line counts. |
| PIT | **1.30.2** / JUnit 5 adapter **1.2.3** | Six mutants, all killed; same fixture with one test fails the unchanged **75%** gate (50%). Runs separately from `verify`, not wired into CI. |
| Reproducibility | JAR plugin **3.5.0** / Install plugin **3.1.4** | Clean builds in two workspaces with fixed `project.build.outputTimestamp` produce byte-identical JARs; local `install` has the same JAR and a 4.0.0 POM. No cross-OS, cross-JDK or signed-artifact guarantee. |

**Round 9 lint validation:** the fixture POM now uses a literal `-Xlint:all,-processing` with `failOnWarning=true`.
The generated Lombok constructor/getter are used by real tests. The control with full `-Xlint:all` still fails on
`[processing] No processor claimed…`. Removing the configured processor by substituting a nonexistent processor class
still fails compilation. Raw types and use of a deprecated API fail with their own javac lint diagnostics and the
`-Werror` diagnostic; Error Prone and NullAway negatives remain blocking. Only the isolated controls modify temporary
POM copies. This is fixture validation of the owner-approved narrow exception, not a waiver for other lint categories
or for the JVM's separate Lombok `sun.misc.Unsafe` warning.

The fixture uses POM model 4.0.0. [Maven 4's 4.1.0 build model and 4.0.0 consumer POM](https://maven.apache.org/whatsnewinmaven4.html)
are distinct; test published *parent* semantics and the Spring Boot BOM design separately. The
[official Central publishing plugin](https://github.com/sonatype-nexus-community/central-publishing-maven-plugin#compatibility)
reports that Maven 4 is unsupported and that its lifecycle extension can result in a successful `deploy` without an
upload. The independent [Central probe](central/README.md) validated the supported alternative contract locally:
assemble a Portal bundle from the **same verified artifacts**, then use `USER_MANAGED` via the Portal API (or the
manual Portal bundle path). Live namespace, authentication, signatures, metadata, release gates and acceptance are
not validated. No Maven `deploy`, Central write endpoint, real deployable signature or release was used.

## Formatter and style results (mounted-archive baseline)

The current official-image results are in the [Qodana report](qodana/README.md). The tests below characterize the
previous mounted-archive wrapper and the [superseded full image](image/README.md) using the older Community build
and the original Java scheme; the shared scheme now additionally contains XML formatting settings.

Pinned IntelliJ IDEA **Community Edition 2025.2.6.5**, build **IC-252.28539.166**, uses its bundled JBR
**21.0.9+10-b1038.91** to run the CLI; that is not the project compiler. The candidate
[scheme](style/baseline-java.xml) and [golden layout](style/Layout.java.txt) implement round 8. Docker wraps the vendor
[`format.sh`](https://www.jetbrains.com/help/idea/command-line-formatter.html) rather than using a different formatter. There is no network at formatter runtime, and the vendor tree is
mounted read-only. The analysis includes a deliberately misformatted JEP 513 constructor; the CLI reforms it byte for
byte to the intended source. This is not an inventory of every Java 25 grammar construct.

| Style rule | Positive and negative evidence | Enforcement boundary |
| --- | --- | --- |
| Four spaces, eight-space continuation | Golden layout; tab or wrong continuation indent rejected and rewritten. | IntelliJ |
| Margin 140 | 138-character signature stays inline; 142-character signature wraps; a 140-character literal line passes both tools, a 141-character literal line passes IDEA but fails Checkstyle. | IntelliJ preferred margin + Checkstyle `LineLength` hard cap |
| Braces for `if`, `for`, `while` | Explicit blocks pass; separate unbraced `if`, classic `for`, enhanced `for` and `while` fixtures fail and are repaired. | IntelliJ (tested forms) |
| Always multiline methods, reflow old line breaks | Trivial method inline or `return` split unnecessarily both fail and are rewritten. | IntelliJ |
| One parameter or chained call per line when wrapping | Golden individually wrapped items pass; fixtures with two on a line fail and reformat to the golden layout. | IntelliJ |
| Alphabetical imports and static imports as a final group | Correct order and group pass; normal/static order inversions and a properly separated static-first block pass IDEA but fail Checkstyle. A missing separator fails both. | Checkstyle `CustomImportOrder` closes CLI gaps |
| No normal or static wildcards | Explicit imports pass; the two wildcard fixtures pass IDEA but fail Checkstyle. The XML thresholds help IDE import optimization, which is not the CLI reformat operation. | Checkstyle `AvoidStarImport` |

`-dry` rejected each repairable fixture (exit 1) without rewriting bytes. The non-dry run produced the expected output;
a second non-dry run changed no bytes, and a dry run accepted every repaired file. Remaining formatter settings are
those of this pin. This is not a Java validator or a guarantee for every corner case; compile independently and expand
fixtures when piloting real source layouts. No formatter exception or directive was introduced.

### Distribution and security

The checked archive is the vendor's Community Edition tarball, not the unified or Ultimate distribution. The archive
ships Apache-2.0 `LICENSE.txt` and `NOTICE.txt` for the Community code, a bundled JBR with GPLv2/Classpath Exception
notices, and `license/third-party-libraries.json` plus library-specific notices covering varied terms (including LGPL,
EPL, CDDL and custom terms). Do not treat the whole archive as Apache-2.0 or strip its notices. `Dockerfile` packages
only Debian dependencies: CI can fetch the verified vendor archive and mount it; this repository does not vendor or
redistribute it. Approve a license inventory and obligations before mirroring or shipping any bundle. Check updated
Community or later distributions separately; no slim repackaging is justified by this sample.

The Debian base and the Sonar image are pinned by digest. Debian packages resolve from the configured repositories
at build time, so this is **not** a bit-reproducible container build. Hadolint **2.15.1** exits nonzero with
`DL3008` for those unpinned packages. This is historical evidence for the mounted wrapper, not the current full
candidate. The owner-approved scoped directive and inherited package refresh apply only to the full candidate.
The probe host built the wrapper in **15.68 s**
with the base already present. The IDEA tarball was **1,212,795,755 bytes** (~3.4 GiB extracted); the first transfer
was about **93 s**, followed by about **63 s** for checksum verification and extraction (filesystem timestamps, not
independent stopwatch samples). No such provisioning time is in the formatter runtime measurements.

Trivy **0.76.2** vulnerability inventory is diagnostic, not authorization. Vulnerability DB schema 2 was updated
at **2026-11-28 13:03 UTC**; Java DB schema 1 at **2026-11-28 00:57 UTC**. Counts are package/finding rows, not
unique CVEs, and depend on the DB snapshot and score source. The CVSS column counts a row if any source reports
≥7.0; this is intentionally not a decision on the authoritative score source. None of these inputs is cleared:

| Inventory | Rows | CVSS ≥7.0 | No score |
| --- | ---: | ---: | ---: |
| Debian wrapper image (IDE mount out of scope) | 625 | 151 | 44 |
| SonarQube image (Ubuntu and Java) | 402 | 134 | 9 |
| Extracted IDEA tree (`rootfs`: JAR and Node packages) | 127 | 87 | 6 |

The built wrapper image ID was `sha256:28638eba901442fe6dd232eee9bece84f8891e8c8698bcf6cfe8575c8f5ffd9d`.
The first Sonar image scan exhausted the host's small `/tmp`; the repeat used disk-backed scratch space. Re-run
inventory (with the same Trivy version, recording the current DB timestamp) using e.g.:

```bash
TMPDIR="$work" trivy image --scanners vuln --timeout 5m --format json \
  --output "$work/trivy-formatter.json" baseline-java25-formatter:idea-2025.2.6.5
TMPDIR="$work" trivy image --scanners vuln --timeout 5m --format json \
  --output "$work/trivy-sonar.json" sonarqube@sha256:7b2296713a92b8ea0dd7a083a25faadc59376c9a1e6daf2744a89711c54ea1ba
TMPDIR="$work" trivy rootfs --scanners vuln --timeout 5m --format json \
  --output "$work/trivy-idea.json" "$work/idea"
```

Trivy `fs` detected no language-specific targets in the IDEA tree; that is not a clean scan. Use `rootfs` for the
partial inventory above. Full IDEA/JBR inventory (including native components), SBOM/OSV, license allowlists,
authoritative score source and missing-score handling are open; no waiver is granted.

## SonarQube Community Build results

Server **26.11.0.134175** (`sonarqube@sha256:7b2296713a92b8ea0dd7a083a25faadc59376c9a1e6daf2744a89711c54ea1ba`),
Maven scanner **5.9.0.7382**, bundled SonarJava **8.46.0.59609**, JaCoCo importer **1.7.0.5925**. The server booted
on isolated temporary storage (its regular Docker data directory was refused by Elasticsearch's free-space check).
Embedded H2 is for evaluation only, not a deployment recommendation.

- Main analysis used Java source level 25, compiled classes and the JDK 25 symbol path. It imported one JaCoCo XML
  report, returned 100% fixture line and branch coverage and passed the *stock* Sonar way gate when the scanner waited
  for the result. SCA was skipped by Sonar, and the synthetic copy had no source-control metadata. Neither is a pass.
- The round 8 PR-parameter rejection is historical evidence only. The current probe creates a `main` project and
  performs main analysis and an outage control only. Server startup took **101.76 s**, main scan and stock-gate wait
  **52.86 s**, and the stopped-server control failed with exit 1 after **15.58 s**.
- The stock gate has `new_coverage < 80` as a failure condition and the first analysis returned no `new_coverage`.
  It is not Baseline's 90% gate. The separate [JaCoCo/Git-diff check](coverage/README.md) is independent of Sonar.

**CI design, not installed:** run Community Build only on trusted protected-`main` updates after merge and on a
nightly schedule that resolves/checks out current `main`. Confirm `refs/heads/main` and the exact tested commit before
making a project-scoped token available. Prevent direct pushes or bypasses with owner-configured protection before
using a `push` trigger as a proxy for merged changes. No scanner, token, PR decoration, Sonar required check, or
main-branch impersonation from PR/PR-target/merge-queue events; report **not run**, not passed, if reporting scope.
Run non-Sonar PR gates unchanged, including the independent changed-code gate once trusted wiring is validated.
Preserve owner-selected advisory/required behavior on eligible Main/nightly scans: report findings/outages in advisory
mode; required mode fails closed. No runner, server, protection or gate mode was changed by this spike.

## Wall-clock measurements

Linux x86-64, kernel 6.12.113, Xeon E3-1225 v5 (4 logical CPUs), about 7.6 GiB RAM, Docker 29.10.0, Python 3.13.5,
2026-11-28. Measurements are local elapsed subprocess times on a shared, variably loaded host, not CI benchmarks.
Cold means an empty tool cache as specified, not a cold OS page cache. Only one cold run per reported sample set; warm
median is descriptive, not a performance guarantee. Neither repeated checks nor setup timings are retries to obtain a pass.

| Scope | Cold | Warm samples (s) | Warm median |
| --- | ---: | --- | ---: |
| Round 9 Maven `clean verify`; empty dependency cache online vs populated offline, both clean | 43.38 s | 27.87, 20.00, 22.57 | 22.57 s |
| Round 8 Maven diagnostic run (historical comparator) | 25.60 s | 15.73, 13.70, 10.66 | 13.70 s |
| Round 8 mounted IntelliJ `-dry`, six files; fresh vs reused IDEA state, fresh process/container | 13.01 s | 12.90, 11.70, 11.85 | 11.85 s |

Round 9 ran in parallel with the coverage, Sonar and image probes; this is not evidence of a performance regression.
The updated fixture produced identical JARs in four clean builds (SHA-256
`df9d59cd41b8840f40963c771285f85186421a5867a8f2aadb3fc239c42c6ea7`). PIT took **17.61 s** with classes reused.
The [full formatter image](image/README.md), [Central bundle](central/README.md), and [changed-code coverage](coverage/README.md)
have separate measurements.
Re-measure full provisioning and representative source trees on a GitHub-hosted runner before drawing conclusions
about the ten-minute PR target. Runner cost, AI cost and human review effort were not measured.

## Iterations and review

The initial Checkstyle import check rejected a correctly separated static group; `CustomImportOrder` passed the
positive fixture and detected the intended negative cases. Formatter iterations added an explicit parameter-alignment
setting and corrected the native CLI dependencies. The import experiment separated a missing blank line (detected
by IDEA) from a fully separated static-first block (missed). Sonar provisioning used a disposable data mount after
the free-space failure and handled connection resets during startup. Password generation now guarantees the server's
required character classes. Independent AI review led to narrower scanner credentials, an isolated Maven environment
and cleanup after startup/log failures. A secret scan of Git history and the staged
change with Gitleaks (Debian package 8.16.0) found no leaks. No failed assertion was converted to a passing gate.

## Adoption decisions

| Follow-up | Work deliberately left out of the spike |
| --- | --- |
| [#2 – Maven parents](https://github.com/rPraml/baseline/issues/2) | Define `@NullMarked` scope beyond the sample class; verify additional annotation processors (including generated APIs and processor-failure controls) with the narrow lint exception and `-Werror`. Validate real Spring Boot, multi-module and applicable integration/native configurations. |
| [#9 – formatter clearance](https://github.com/rPraml/baseline/issues/9) and [#3 – CI/security](https://github.com/rPraml/baseline/issues/3) | Confirm vendor support/licensing for the standalone formatter; resolve remaining findings, JBR/native inventory, SBOM/OSV and license checks. Automate official digest updates and rescans; no self-packaging or derived publishing without explicit clearance. No production workflows installed here. |
| [#10 – trusted coverage](https://github.com/rPraml/baseline/issues/10) | Treat `N/A` separately from `PASS` (including inlined constants), bind reports to the trusted build SHA, validate multi-module ≥90% coverage, and separately enforce ≥95% security-critical line coverage. |
| [#11 – Central](https://github.com/rPraml/baseline/issues/11) | Verify namespace, signatures, metadata, Maven 4 parent semantics and exact artifact provenance; any live `USER_MANAGED` validation needs separate owner authorization. |
| [#12 – protection and benchmarking](https://github.com/rPraml/baseline/issues/12) | Configure owner-approved branch protection and trusted checks; benchmark hosted cold/warm provisioning and representative builds. At initial inspection `main` reported unprotected; no protection or Sonar scheduling changes were made here. |


- Required security, licensing, coverage and applicable architecture checks outside this experiment are **not validated**.
  No silent skips, threshold reductions, CI/protection changes, publishing or consumer changes. Independent review and
  human approval are still required before merge. The round 9 independent AI review led to disabling host Maven startup
  hooks in the loopback probe and checking the changed-line metric's inlined-constant blind spot.
