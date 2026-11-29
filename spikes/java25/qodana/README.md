# Official Qodana JVM Community formatter probe

This is an **unmodified vendor image**, not a new Dockerfile, a Qodana code-inspection gate, or approval to roll out.
The [owner follow-up](https://github.com/rPraml/baseline/pull/7#issuecomment-7245319838) and `main` at
`6ae1e6d9a148bffb129039d4eedde0d2c154cd44` supersede the [self-packaged formatter experiment](../image/README.md).
No consumer, workflow, package, or registry was changed.

## Image and entry point

JetBrains' [deployment guide](https://www.jetbrains.com/help/qodana/deploy-qodana.html) and
[JVM guide](https://www.jetbrains.com/help/qodana/jvm.html) list `jetbrains/qodana-jvm-community:2026.3`.
On 2026-11-28 it resolved to the following identities (not a mutable-tag runtime dependency):

| Artifact | Identity |
| --- | --- |
| Multi-platform index | `sha256:5420d961a4f3a850adc47fc6565916eb6fe558f3205f511ac7bc75b98812c37e` |
| Exercised Linux/amd64 manifest | `sha256:d14060d3c0d968c344fcbbc1f6631beeb0e4392cb38602de44a96dccd50e989c` |
| Linux/arm64 manifest, not exercised | `sha256:adfeb9511dc47ed221b80d6dc633d5551c67985d083dddea341049c16c306f64` |
| Local amd64 image config ID (verified against manifest) | `sha256:0fc70bbdafc1328a61ad06766322bf2bfff5a2baad2db79df8dc7f1156a04714` |
| Qodana CLI / IntelliJ formatter / bundled JBR | `2026.3.442` / `2026.3 IU-263.8362` / `25.0.5.0.3+1-b635.90` |

The vendor entrypoint is `/opt/idea/bin/qodana` (default UID `0`). Its help is for inspection and reports;
`scan --help` advertises `--apply-fixes` and `--cleanup`, not a dedicated formatter. The
[Quick-Fix documentation](https://www.jetbrains.com/help/qodana/quick-fix.html) limits that feature to paid tiers,
so the probe does not invoke it. Instead, overriding the entrypoint to the *shipped* `/opt/idea/bin/format.sh`
uses the [IntelliJ CLI syntax](https://www.jetbrains.com/help/idea/command-line-formatter.html): `-dry` for check,
no `-dry` for write, and `-s /style.xml` for the existing round-8 XML. `IU` is the observed formatter build banner,
not evidence of an Ultimate Qodana entitlement. The IDE CLI is documented, but the Qodana deployment guide does not
promise this path or standalone formatter operation as a stable Qodana container interface.

## Reproduce locally

On a trusted Linux/amd64 host with Bash/POSIX shell, Python 3.11+, and local Docker, from the repository root:

```bash
set -euo pipefail
ref=docker.io/jetbrains/qodana-jvm-community@sha256:d14060d3c0d968c344fcbbc1f6631beeb0e4392cb38602de44a96dccd50e989c
docker pull --platform linux/amd64 "$ref"  # only provisioning needs registry access
spike=spikes/java25
cache="$HOME/.cache/baseline-spike"
# Point this at an earlier successful probe.py build output (containing repository/).
build_output="$cache/r9-build"
out=$(mktemp -d "$HOME/baseline-qodana.XXXXXXXX")
python3 -B "$spike/qodana_probe.py" "$out/results" \
  --java-home "$cache/zulu25.38.201-ca-jdk25.0.5.1-linux_x64" \
  --maven-home "$cache/apache-maven-4.0.0-rc-7" --baseline-build "$build_output"
```

For the bundled formatter, use `spikes/java25/qodana/format check <source-dir>` or `write <source-dir>`. It
recursively handles both `*.java` and `*.xml`; check uses a read-only source mount and write changes files in place.
Use a trusted, explicitly scoped tree or scratch copy: the recursive formatter does **not** exclude `target/`, `.git/`
or other generated files. It rejects trees without Java or XML files. The probe uses the same
[formatting/Checkstyle matrix](../style_probe.py) as the prior experiment; the [Baseline scheme](../style/baseline-java.xml)
now also specifies XML formatting. Checkstyle runs offline from a scratch copy of the Maven cache, not the container. IntelliJ can overlay the XML with project-local settings such as `.editorconfig`;
consumer layout and trusted scope are not validated here.

Runtime uses `--pull=never`, `--network none`, explicit empty `QODANA_TOKEN`, a non-root host UID/GID, read-only root
filesystem, all capabilities dropped and no-new-privileges. The style bind and check source bind are read-only;
write makes *only* the source bind writable outside ephemeral state. `/tmp` holds writable home/JNA state.
A first strict run failed with exit 5 because the IDE tried writing under `/mnt/agent/work/.../logs/plugins` on the
read-only root. Setting normal IDEA path JVM properties alone did not resolve it; a bounded tmpfs at `/mnt/agent/work`
allowed the unchanged image to run. No account, token, Cloud connection or host Docker socket was passed inside.

## Results and wall-clock timings

- The original Java code-style scheme accepted all six canonical Java fixtures (including the Java 25 flexible constructor body,
  JEP 513). Empty input and an unsafe newline-ending mount path were rejected with exit 2; the latter did not
  touch an existing sibling path. This is a formatting and parsing fixture, not an exhaustive Java 25 grammar
  test or a Qodana inspection/compilation test.
- The `-dry` check rejected all 12 intended format variants with exit 1, without changing any bytes. Write
  restored the exact golden bytes for 11 fixtures, including the deliberately broken JEP 513 layout. The
  remaining signature fixture met the margin and continuation-indentation assertions. A dry recheck passed and
  a second write left every file byte-identical.
- Four/eight-space indentation, brace insertion, multiline methods, reflow, preferred margin, parameter and
  chain wrapping retained the tested behavior. The bundled CLI still does not enforce lexical import ordering,
  the static-last rule for already separated groups, either wildcard rule, or a hard margin on an indivisible
  literal. The existing Checkstyle controls caught these gaps and the missing static group separation; the
  canonical source passed Checkstyle. Formatter-only must not be treated as complete style conformance.

| Operation | Fixture | Wall time |
| --- | --- | ---: |
| First timed dry check | Six canonical files | 9.27 s |
| Subsequent dry checks | Same six canonical files | 7.09 / 6.85 / 6.29 s (median 6.85 s) |
| Failing dry check | 12 bad layouts | 7.69 s |
| Write / dry recheck / second write | Same 12 files | 8.41 / 7.70 / 6.74 s |
| Checkstyle positive / negative | Complementary rules | 4.11 / 4.15 s |

Each formatter invocation started a fresh process/container and empty tmpfs state. The later checks may benefit
from host page caches; they do not reuse an IDE cache. These are local observations on a variably loaded host,
not CI timings. Earlier probe activity warmed the host, so the first timed check is not a cold host run.
ShellCheck 0.10.0 and shfmt 3.8.0 passed. Independent review added the rejected-mount-path control.

**Decision:** the direct-image route worked technically on amd64, without bundling an IDE or using paid Quick-Fix.
Do not adopt or set a required gate until supported use and license scope, security, and CI scope/protection are
resolved. If the checked entrypoint is unsupported or rights cannot be confirmed, return to the owner for an
alternative official distribution decision; do not revive the self-packaged image.

## XML formatting follow-up

The shared scheme uses four-space XML indentation, eight-space continuations, aligned/wrapped attributes, and no
intentional XML text wrapping. XML has a 10,000-column formatter margin rather than Java's 140: with the default
margin the IDE inserted a line break into the significant text of a Maven compiler `<arg>` even with text wrapping
disabled. This large XML margin favors value preservation; it is not a guarantee for arbitrarily long or mixed-content
XML. An explicit mixed-content control (`<p>one <b>two</b> three</p>`) acquired a newline inside the `p` text,
and a text value containing repeated spaces was collapsed. Such files need a separate semantic review or must not be
passed to the formatter; this wrapper cannot guarantee their preservation. Review semantic whitespace and values,
especially Maven arguments, XML text and CDATA. The CLI is a formatter, not an XML validator or a semantic equivalence
checker; check the repository scope and XML semantics separately. The added XML settings do not change the existing Java settings.

The repeatable `qodana_probe.py` matrix includes a malformed-format XML control with a long text value, attributes,
a comment, and nested elements. Check exited 1 without writing; write then check passed; a second write was
byte-identical, and the long text, comment, attributes and structure matched. A mixed Java/XML directory also failed
check without modifying either file, was repaired in one write, and was byte-identical on a second write. Java
positive/negative, repair, idempotence and complementary Checkstyle tests were rerun with the same scheme. For the repository cleanup,
20 tracked XML files were formatted in an isolated tree; a DOM comparison of the 19 non-scheme files against
pre-cleanup Git confirmed element order, attributes, leaf values, nonblank text, comments, doctype and processing
instructions. The 20th, the scheme, intentionally gained XML options. All 20 passed check, and a second write left
their bytes unchanged. This is fixture evidence, not a guarantee for arbitrary future XML.

## Usage terms and clearance

The [pricing documentation](https://www.jetbrains.com/help/qodana/pricing.html) identifies Qodana Community for JVM
as free and not requiring a Cloud account. The [Community Linters Agreement](https://www.jetbrains.com/legal/docs/agreements/qodana/community-linters/)
v1.2 says no activation (§4.2), requires using the most up-to-date version (§3.1), and grants conditional installation
and use for Review/Reports (§3.2(A)(i)). It allows limited placement on authorized third-party machines (§3.2(A)(ii)),
not general redistribution; §3.2(B) limits modification, derivative works and third-party distribution. See the
[vendor image listing](https://hub.docker.com/r/jetbrains/qodana-jvm-community) and
[component license inventory](https://www.jetbrains.com/legal/third-party-software/?product=QDJVMC) for bundled notices.
The shipped CLI and a successful offline write test do **not** themselves establish that the Community Review grant
covers standalone reformatting; confirm the intended use and supported entrypoint with JetBrains or license review
before adoption. Pin reviewed digests, use daily update proposals, and reconcile the up-to-date requirement with
review/clearance hold times. Do not mirror, repackage or publish a derived image without explicit rights and clearance.

## Size and security

The amd64 manifest sums to **1,007,755,351 compressed layer bytes (0.94 GiB)**, excluding config and manifest.
Docker reports **2,772,588,723 bytes (2.58 GiB)** uncompressed. First local pull took **64.419 s** (some base layers
may have been shared/cached). Compare only as an indication against the historical self-packaged estimate of
**1.17 GiB** compressed and **3.49 GiB** unpacked; no representative hosted-runner benchmark was performed.

[Security inventory](../security/README.md#official-qodana-image-follow-up): **666** finding rows, **253** at CVSS ≥7,
**44** unscored. Although the raw total is lower than before, the number at ≥7 is higher. Detection targets differ;
this comparison is not a count of security fixes. Tokenless offline use is defense in depth, not a vulnerability
waiver. No security, OSV, native/JBR inventory or license clearance; production work stays in
[#9](https://github.com/rPraml/baseline/issues/9)/[#3](https://github.com/rPraml/baseline/issues/3).
