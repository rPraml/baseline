# Java 25 spike: image vulnerability triage (round 9)

**No image clearance and no exceptions proposed, approved or installed.** This is offline defensive triage, not a
release gate. The old Debian wrapper did **not** include IntelliJ, and the extracted IDE report did **not** cover
the complete native runtime. See the [round 9 decisions](../../../profiles/java.md#compatibility-spike-decisions-round-9)
for policy. The complete image was scanned separately after the first actionable patch.

## Official Qodana image follow-up

Trivy **0.76.2** rescanned the exact unmodified `linux/amd64` [Qodana vendor image](../qodana/README.md), local
config `sha256:0fc70bbdafc1328a61ad06766322bf2bfff5a2baad2db79df8dc7f1156a04714`, in **114.364 s**.
The freshness commands found the vulnerability DB (2026-11-28 13:03:49 UTC) and Java DB
(2026-11-28 00:57:53 UTC) still current; the scan did not fetch them again. `qodana/formatter.json` SHA-256:
`5ab37e860cb889d2d793f2c5473429afcc2fca60d8723dcc414bc021adb4c3cd`.

| Scope | Package records | Rows | CVSS ≥7 | Below 7 | Unscored |
| --- | ---: | ---: | ---: | ---: | ---: |
| Debian 13.7 | 135 | 567 | 185 | 339 | 43 |
| JAR | 428 | 44 | 34 | 10 | 0 |
| Go binaries | 98 | 55 | 34 | 20 | 1 |
| **Total** | | **666** | **253** | **369** | **44** |

Of the ≥7 rows, 115 have fix hints; 59 rows straddle the threshold across reported CVSS scores. The 44 unscored
rows remain open; notably `golang.org/x/crypto` has the unscored `GO-2026-5932`. The earlier patched zstd finding
**CVE-2026-124851** is detected in the vendor's `libzstd1`; request vendor evidence or a patched digest rather
than applying a local image change. Compared with the historical self-package scan (749 / 237 / 48), the counts
are not a remediation delta: OS, JAR and Go coverage differs from the prior OS, JAR and Node image. The intended
controls (offline, no token, non-root, minimal mounts) do not clear findings. Trivy's diagnostic CycloneDX 1.7
inventory lists 663 components and emitted CDDL/GPL SPDX-mapping warnings. Native/JBR completeness, OSV and
license clearance remain open in [#9](https://github.com/rPraml/baseline/issues/9)/[#3](https://github.com/rPraml/baseline/issues/3).

Use the `ref` pinned in the [Qodana reproduction](../qodana/README.md) and a disk-backed cache. After pull, on
that exact local digest, a credential-free shell with no inherited `TRIVY_*` filter settings can reproduce the inventory:

```bash
set -euo pipefail
cache="$HOME/.cache/baseline-spike"
out="$cache/qodana"
mkdir -p "$out/tmp"
export TMPDIR="$out/tmp"
trivy_local() { "$cache/trivy/trivy" --config /dev/null --cache-dir "$cache/trivy-cache" "$@"; }
trivy_local image --download-db-only --timeout 4m
trivy_local image --download-java-db-only --timeout 4m
trivy_local image --image-src docker --ignorefile /dev/null --skip-db-update --skip-java-db-update \
  --offline-scan --timeout 5m --scanners vuln --list-all-pkgs --format json --output "$out/formatter.json" "$ref"
python3 -B spikes/java25/security/triage.py "$out/formatter.json" \
  --expect-type debian --expect-type jar --expect-type gobinary --rows > "$out/triage.json"
trivy_local convert --format cyclonedx --output "$out/formatter.cdx.json" "$out/formatter.json"
```

## Historical follow-up: self-packaged image with current APT packages

Trivy 0.76.2 inventoried final local image `sha256:857ca40b41b3c66c5b5f11e41f4fe305b36198b7a95f491ee75140445a5d8acf`
in **170.828 s**. The refresh commands found the vulnerability DB (2026-11-28 13:03:49 UTC) and Java DB
(2026-11-28 00:57:53 UTC) still current, so the paired comparison uses the same snapshot as the previous full
image. `followup-final/formatter.json` SHA-256 is
`b003f4c8a174fab7bceae72ae65aecd637d1b925575fc50c4119f081aea4ce77`.
The 108 Debian records matched the [exact dpkg inventory](../image/installed-packages.tsv) after reconstructing
Trivy's split epoch, version and revision fields. This is OS inventory agreement, not complete component coverage.

| Scan of final `0.1.1` | Rows | CVSS ≥7 | Below 7 | Unscored |
| --- | ---: | ---: | ---: | ---: |
| Debian | 622 | 150 | 430 | 42 |
| JAR | 108 | 77 | 31 | 0 |
| Node | 19 | 10 | 3 | 6 |
| **Total** | **749** | **237** | **464** | **48** |

The `shadow` security update removed the two prior unscored **CVE-2026-135901** rows for `login.defs` and `passwd`.
Six other `shadow` rows still exist at the new installed version; the version-sensitive diff reports eight removed
and six added keys, **not** six new advisory/package/path associations. `libzstd1` remained at the patched version
and CVE-2026-124851 was not reintroduced. The **237** ≥7 rows are unchanged (87 with fix hints), 72 rows still
straddle the threshold by score source/version, and the 48 unscored rows still require assessment. No waivers.
The diagnostic CycloneDX 1.7 inventory has 727 component records and SPDX license mapping warnings for CDDL/GPL and
LGPL strings. Complete native/JBR coverage, OSV, redistribution and license clearance remain blocked in
[#9](https://github.com/rPraml/baseline/issues/9) and [#3](https://github.com/rPraml/baseline/issues/3).

## Historical round 9 complete image and patch

Trivy 0.76.2 scanned the exported image with the same frozen vulnerability/Java DB snapshots as the prior inventory.
The report `r9-final-formatter.json` (SHA-256 `0775d2c46bb059f09702603db0dbef8c3c506e40e878066fbc339d24bc15c3ca`)
identifies local config `sha256:65218d5345ce2013369b8e8c328bd22ccc871c07d0c21a7c4892c024198e92ba` and detects
Debian, JAR and Node targets (this does not establish native/JBR coverage). Counts use the conservative diagnostic
CVSS rule defined below:

| Complete formatter | Rows | ≥7 | Unscored | Scores straddle 7 |
| --- | ---: | ---: | ---: | ---: |
| Before pinned zstd update | 752 | 238 | 50 | 72 |
| After pinned zstd update | 751 | 237 | 50 | 72 |

The Debian security repository provided `libzstd1=1.5.7+dfsg-1+deb13u1`. The package was pinned, the image rebuilt,
its installed version verified with `dpkg-query`, and the same-snapshot rescan no longer found **CVE-2026-124851**.
This closes that patch experiment, not image clearance. Of the remaining ≥7 rows, 87 carry a fix hint (77 JAR,
10 Node) and 150 do not (Debian); the 464 rows below 7 do not grant clearance either. The same 44 Debian and 6 Node
unscored rows as before remain open; their preliminary dispositions are below. Never infer a zero score or apply an
advisory source preference from the counts. Use the targeted changes below and require a fresh assessment of the
actual release digest. Neither isolation nor a candidate false match suffices for an exception.

## Saved evidence and reproducible classification

The inputs are in `~/.cache/baseline-spike/` (keep raw reports/logs local). Trivy **0.76.2**, report schema 2;
vulnerability DB schema 2 updated **2026-11-28 13:03:49 UTC**, Java DB schema 1 updated **2026-11-28 00:57:53 UTC**
(local cache metadata; Trivy JSON alone does not attest the DB inputs). All four reports were read:

| Saved file | Scope / provenance | SHA-256 of JSON |
| --- | --- | --- |
| `trivy-baseline-java25-formatter.json` | Wrapper image ID `sha256:28638eba901442fe6dd232eee9bece84f8891e8c8698bcf6cfe8575c8f5ffd9d`, Debian 13.8 | `6ea9ecb085df9a5ade0d1ef93b710e00828b7445e47e6bb5ce6659e9fad80d75` |
| `trivy-idea-rootfs.json` | Extracted IDEA Community 2025.2.6.5; JAR and Node detections only | `6240732a1d4dd8ac0cbec350c5c974e31c1dc57f86b4f77160e3571cca6a8595` |
| `trivy-idea.json` | `fs` found no language targets; **invalid as clearance evidence** | `efedbaa6b8d098decf4e123f0e728fed727e53def5b9ab0f1a04135e38a8b189` |
| `trivy-sonarqube.json` | Community Build 26.11.0.134175, `sonarqube@sha256:7b2296713a92b8ea0dd7a083a25faadc59376c9a1e6daf2744a89711c54ea1ba`, Ubuntu 24.04 and JAR | `183df8a550aeb87ceebfc09ed0f8ac123ed241cf178e506ea747caa83da497ae` |

Count **finding rows**, not unique advisories: repeated versions, file locations and distro binary packages matter.
For diagnostic prioritization, use the maximum populated numeric CVSS base score (`V2Score`, `V3Score`, `V40Score`)
across all sources in each row, including a real zero. Record threshold disagreements, including across CVSS versions.
Scoreless rows stay **unscored** regardless of severity label, status, vector-only data or a fix hint. This reproduces
historical conservative counts only. The [current Baseline policy](../../../profiles/security.md) uses the highest
attributable CVSS v3.1 or v4 base score and does not treat v2 as a gate score. Use the distro tracker and binary/source package mapping for applicability and backports; a score on an
upstream issue is not proof that the affected code is present. Do not substitute Trivy HIGH/CRITICAL for CVSS ≥7.0.

`FixedVersion` is a **hint** from the advisory, not proof of what is installed, what can be installed on that branch,
or even that a usable version exists. `Status: fixed` refers to a fix in the feed, not a clean artifact. A missing hint
also does not prove no fix anywhere. Confirm actual version/backport, rebuild and rescan. Prioritize ≥7 with applicable
fixes; for ≥7 without a fix, verify match and replacement upstream or hold. Track <7 normally, without treating that
band as broader clearance. Assess **all** unscored rows individually (see below), regardless of a fix hint.

| Scope | Package records | Rows | ≥7 (hint / no hint) | <7 (hint / no hint) | Unscored (hint / no hint) | Scores straddle 7 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Wrapper Debian | 108 | 625 | 1 / 150 | 0 / 430 | 2 / 42 | 38 |
| IDEA JAR | 558 | 108 | 77 / 0 | 30 / 1 | 0 / 0 | 29 |
| IDEA Node | 60 | 19 | 10 / 0 | 3 / 0 | 5 / 1 | 5 |
| Sonar Ubuntu | 145 | 335 | 70 / 14 | 137 / 105 | 3 / 6 | 19 |
| Sonar JAR | 760 | 67 | 50 / 0 | 16 / 1 | 0 / 0 | 26 |

Totals: wrapper **625 / 151 / 44**, IDEA rootfs **127 / 87 / 6**, Sonar image **402 / 134 / 9** (rows / ≥7 /
unscored). No valid totals for the empty `fs` result. Do not add the wrapper and IDE figures and call that the
complete image inventory.

### Recommended actions by artifact

- **Wrapper/base:** Validate a newer Debian digest and a pinned, maintained package set. The old `libzstd1`
  `CVE-2026-124851` points to `1.5.7+dfsg-1+deb13u1`; the two unscored shadow binary rows also have a Debian fix
  hint. Confirm available versions via the relevant security suite and automate digest/package update proposals.
  `linux-libc-dev` accounts for 56 ≥7 rows without hints; inspect why headers were pulled in (including via development
  packages) and try only runtime dependencies if the real formatter fixture still passes. Check the host kernel
  separately; don't translate a source-package match on headers into a container runtime kernel vulnerability or dismiss
  every kernel-related row. For remaining matches, verify Debian source/binary mapping and applicable backports.
- **Complete formatter:** Prefer an updated, verified vendor distribution with its bundled JBR and plugins, not hand
  swaps of embedded JARs. The 77 IDEA JAR ≥7 hints (notably Netty, protobuf, Guava and Jackson) are upstream library
  release hints, not a JetBrains fix commitment. Verify exact code/version for nested or shaded matches and match them
  against vendor updates. Review all 19 Node results for the distinction between bundled editor extensions and npm
  code; grammar names alone are not reliable npm identities. Verify native/JBR coverage separately (vendor inventory,
  bundled JBR version and vendor advisories, native package/file inventory); a complete image scan can still lack a
  detector for these components. Re-run canonical formatter positives, rejections and idempotence on the exact proposed
  image after updates. Keep non-root, no runtime network and limited mounts as defense in depth, not exemptions. No
  redistribution until both security and license clearance; preserve vendor and third-party notices.
- **SonarQube server:** Prefer a refreshed official Community Build digest, and check Ubuntu package/backport evidence
  for the 70 OS ≥7 rows with hints (e.g. Kerberos, Expat, binutils) and 14 without. For the 50 ≥7 JAR rows, including
  bundled Elasticsearch libraries, use supported Sonar upgrades rather than swapping dependencies inside the appliance.
  Retest startup, Java 25/JaCoCo import and gate/error reporting on the replacement. Scope inbound access to trusted
  use, isolate the scanner and avoid putting privileged analysis credentials in untrusted PR jobs. Runtime isolation
  is not an exception. Sonar source analysis is distinct from the Trivy **Sonar server image** scan: the existing
  disposable [Sonar probe](../sonar_probe.py) exercised main/Java 25 analysis, stock gate and outage handling; PR
  analysis is unsupported here, SCA was skipped, and a green stock gate is not security/dependency or changed-code
  coverage clearance. Follow round 9 main-only post-merge/nightly analysis and the existing owner-controlled modes.

## Unscored ledger (all 59 saved rows; none cleared)

Group only where the underlying assessment/action applies to every listed ID/package row. These are preliminary
manual dispositions on the saved inventory: update, investigate identity or verify exposure; **all remain open**.
No new numerical score is inferred. Use `--rows` to get exact installed versions, paths, source and fix strings, and
recheck each carried/new row on the candidate. Debian/Ubuntu facts below describe what the saved reports say; confirm
current applicability/fixes from the appropriate distro tracker and vendor before closing anything.

### Debian wrapper (44)

| Rows | Package(s) and advisory IDs | Assessment and next action |
| ---: | --- | --- |
| 1 | `bash` — `TEMP-0841856-B18BAF` | Local privilege boundary concern. Check whether the wrapper or its child processes invoke Bash specifically, and confirm the affected binary/configuration with Debian. Non-root is not proof of non-applicability. |
| 1 | `dpkg` — `CVE-2026-91094` | Source-package unpacking concern. Check whether affected unpacking utility is shipped or used at build/runtime; use trusted build inputs and verify Debian package status. |
| 8 | `libc-bin`, `libc-dev-bin`, `libc6`, `libc6-dev` — each `CVE-2026-121758`, `CVE-2026-124024` | Character conversion code, matching multiple glibc binaries. Identify delivered modules/encodings and update glibc as a set. Remove unused dev packages only after formatter validation. |
| 5 | `libexpat1` — `CVE-2026-124317`, `CVE-2026-128241`, `CVE-2026-134703`, `CVE-2026-137951`, `CVE-2026-137992` | Separate XML parsing/build-option cases from the `xmlwf` tool case (`128241`). Verify library options, consumers and whether the tool is shipped. Seek Debian backports; an Ubuntu hint is not a Debian package update. |
| 7 | `libseccomp2` — `TEMP-0000000-402D17`, `TEMP-0000000-414660`, `TEMP-0000000-43231F`, `TEMP-0000000-AE2C66`, `TEMP-0000000-ED49F3`, `TEMP-0000000-F88C7E`, `TEMP-0000000-FCA4C0` | Rule compilation/processing can affect sandbox correctness or stability. Verify Debian's linked GHSAs and image library consumers, and assess the host/container runtime independently. Verify removal if unnecessary; do not disable seccomp. |
| 3 | `libssl3t64`, `openssl`, `openssl-provider-legacy` — each `CVE-2026-84785` | QUIC availability; Debian feed says deferred. Check which binaries include/enable QUIC and monitor vendor fixes. Network-off formatter reduces exposure but does not settle image applicability. |
| 11 | `linux-libc-dev` — `CVE-2024-21963`, `CVE-2026-0004`, `CVE-2025-40247`, `CVE-2026-63805`, `CVE-2026-63819`, `CVE-2025-40025`, `CVE-2026-31536`, `TEMP-0000000-F7A20F`, `CVE-2026-99809`, `CVE-2026-99810`, `CVE-2026-99811` | Kernel/host matters (IOMMU, CPU, DRM, crypto, filesystems, SMB, journald context and VFIO variants). Suspect kernel-source matches against user-space headers. Verify package contents and image use, test removing unnecessary headers, and route actual host kernel issues to the runner owner. Not an image exception. |
| 2 | `login.defs`, `passwd` — each `TEMP-0628843-DBAD28` | Legacy shadow issue association; verify Debian's relation to `CVE-2005-4890` and affected files in each binary package. Low label/default non-root do not establish exclusion. |
| 2 | `login.defs`, `passwd` — each `CVE-2026-135901` | `newgidmap` issue, distro fix hint `1:4.17.4-2+deb13u1`. Verify binary-package attribution, update shadow packages where appropriate and check installed versions. |
| 2 | `perl-base` — `CVE-2026-82560`, `CVE-2026-40558` | Pod::Text resource usage and Net::FTP data connection trust, respectively. Check whether these modules are in this binary package and used; follow Debian mapping/fixes; sparse score data is not low risk. |
| 1 | `sysvinit-utils` — `TEMP-0517018-A83CE6` | Installer scenario is not part of normal formatter operation. Verify affected installer functionality is absent in this artifact; track Debian disposition, not a package-wide waiver. |
| 1 | `tar` — `TEMP-0290435-0B57B5` | Remote tape helper issue, not all archive processing. Check the helper and callers in build/runtime and follow Debian status. |

### Extracted IDEA Node (6)

Checked the corresponding cached `plugins/textmate/lib/bundles/` manifests and directory contents: the four bundles
have VS Code language/grammar contributions and grammar/resource files, not a copy of the advisory's npm runtime in
those directories. This is evidence of probable **identity mismatches**, not a review of the entire product, and not
portable to a rebuilt image. Confirm upstream extension provenance and absence of affected code for each row and exact
candidate digest (including other bundled locations), then seek analyzer or vendor VEX correction if proven.

| Rows | Package and advisory IDs | Assessment and next action |
| ---: | --- | --- |
| 1 | `cmake` 0.0.17 — `NSWG-ECO-233` | CMake language grammar, not evidence of the advisory's downloader. `<0.0.0` is not an installable fix recommendation; confirm upstream identities. |
| 1 | `diff` 1.0.0 — `GHSA-h6ch-v84p-w6p9` | `.diff` grammar vs npm implementation affected by a denial of service. Verify provenance and do not follow the npm fix string for grammar assets. |
| 3 | `handlebars` 1.0.0 — `GHSA-g9r4-xpmj-mj65`, `GHSA-q2c6-c6pm-g3gh`, `NSWG-ECO-519` | Grammar contributions, not evidence of the npm template engine. Verify affected implementation separately for pollution, code execution and availability advisories. |
| 1 | `markdown` 1.0.0 — `GHSA-wx77-rp39-c6vg` | Located under `markdown-basics`, not evidence of the npm parser in the denial-of-service advisory. Confirm package attribution; no fix hint in saved report. |

### SonarQube Ubuntu (9)

| Rows | Package and advisory IDs | Assessment and next action |
| ---: | --- | --- |
| 3 | `libexpat1` — `CVE-2026-124317`, `CVE-2026-128241`, `CVE-2026-134703` | XML library/tool attribution as above. Ubuntu hint `2.6.1-2ubuntu0.7`; prefer a refreshed official digest and confirm installed package/tool and applicability. |
| 4 | `libgnutls30t64` — `CVE-2026-67693`, `CVE-2026-88647`, `CVE-2026-88648`, `CVE-2026-95210` | Certificate validation/identity concerns. Inventory OS TLS clients (Java TLS is separate); confirm affected paths and Ubuntu backport; TLS in front of Sonar does not address all outbound client paths. |
| 2 | `librtmp1` — `CVE-2026-112060`, `CVE-2026-112061` | RTMP parsing/memory safety. Confirm whether it is a transitively shipped but unused library, determine network/protocol exposure and pursue an upstream base update or supported removal. |

For current images, record one assessment per row or an explicit mapping to shared evidence: exact platform/digest,
package/version/path/advisory, score and source (or missing), affected code/configuration, exposed inputs, vendor fix
or correction, action, responsible owner and review date. Unassessed rows remain unresolved; assessment alone does
not clear an applicable finding. An exception proposal needs a single advisory and exact affected artifact and
component, evidence of applicability/exposure and compensating controls, residual risk, why timely remediation is
not possible, tracked remediation, named owner/approver and an expiry/review trigger. Revisit on rebuild, digest,
score or exposure change. A low severity label, no scanner score, no current fix, sandboxing, or a probable mismatch
on the *historical* artifact is insufficient. Prefer a verified attribution correction over accepting risk; no
ignore files, policy changes or automatic approvals are supplied.

## Run and compare (local, no credentials)

From the repo root, classify the saved results with Python 3.11+. Output defaults to counts and provenance;
`--rows` adds the evidence fields, including paths. `--previous` also emits row-level deltas. Keep this output local;
share reviewed aggregate counts/decisions, not logs, full report contents or sensitive build details.

```bash
c="$HOME/.cache/baseline-spike"
triage=spikes/java25/security/triage.py
python3 "$triage" "$c/trivy-baseline-java25-formatter.json" --expect-type debian
python3 "$triage" "$c/trivy-idea-rootfs.json" --expect-type jar --expect-type node-pkg --rows
python3 "$triage" "$c/trivy-sonarqube.json" --expect-type ubuntu --expect-type jar
# Negative coverage check: expected exit 2, no scan targets.
python3 "$triage" "$c/trivy-idea.json" --expect-type jar
```

To make new evidence, use pinned Trivy 0.76.2 (verified binary) on a trusted test host, a credential-free shell with
no inherited `TRIVY_*` overrides, and a private, disk-backed scratch directory. Populate both DBs once and freeze them
for this set; keep version output, DB metadata/hashes, scan exit/status/logs, image digest or local image ID and
platform, Dockerfile/build revision and artifact inputs with the reports. Use the locally built/pulled exact
`linux/amd64` artifact (not a mutable tag); verify its identity/platform before scanning. Set `FORMATTER_IMAGE` and,
for a Sonar rescan, `SONAR_IMAGE` to those references. Do not deploy or publish to scan an image.

```bash
set -eu
umask 077
work=$(mktemp -d "$HOME/java25-security.XXXXXXXX")
mkdir -p "$work/tmp"
export TMPDIR="$work/tmp"
trivy_local() { trivy --config /dev/null --cache-dir "$work/cache" "$@"; }
trivy_local image --download-db-only
trivy_local image --download-java-db-only
trivy_local --version > "$work/trivy-version.txt"
sha256sum "$work/cache/db/trivy.db" "$work/cache/java-db/trivy-java.db" > "$work/db-hashes.txt"
scan() {
  trivy_local "$@" --scanners vuln --pkg-types os,library --detection-priority precise \
    --ignorefile /dev/null --list-all-pkgs --skip-db-update --skip-java-db-update \
    --offline-scan --timeout 10m --format json
}
: "${FORMATTER_IMAGE:?set the exact locally built formatter image reference}"
docker image inspect --format '{{.Id}} {{.Os}}/{{.Architecture}} {{json .RepoDigests}}' \
  "$FORMATTER_IMAGE" > "$work/formatter-image.txt"
scan image --image-src docker --output "$work/formatter.json" "$FORMATTER_IMAGE" 2> "$work/formatter.log"
# If comparing the Sonar server, use a locally pulled digest-pinned image:
if [ -n "${SONAR_IMAGE:-}" ]; then
  docker image inspect --format '{{.Id}} {{.Os}}/{{.Architecture}} {{json .RepoDigests}}' \
    "$SONAR_IMAGE" > "$work/sonar-image.txt"
  scan image --image-src docker --output "$work/sonar.json" "$SONAR_IMAGE" 2> "$work/sonar.log"
fi
```

This is unfiltered inventory, not CVSS gate execution. A failure, warning affecting coverage, missing target or
incomplete scan is not a successful check; review logs and expected package inventory. To compare an already saved
`round9-*` report, substitute its path after confirming its scan metadata. For the full formatter use all expected
types; if Node/JAR/OS coverage differs, investigate the scope or record the gap rather than dropping the assertion.
Use the corresponding distro type if the base changed. Examples after the scan above:

```bash
python3 "$triage" "$work/formatter.json" --expect-type debian --expect-type jar --expect-type node-pkg \
  --rows --previous "$c/trivy-baseline-java25-formatter.json" > "$work/formatter-vs-wrapper.json"
if [ -n "${SONAR_IMAGE:-}" ]; then
  python3 "$triage" "$work/sonar.json" --expect-type ubuntu --expect-type jar \
    --rows --previous "$c/trivy-sonarqube.json" > "$work/sonar-delta.json"
fi
```

The formatter vs wrapper delta adds IDE coverage; it is not a regression count. For more comparable baselines,
compare OS to OS and scan the exact verified IDE trees via `scan rootfs --output <new-report> <ide-tree>` and compare
JAR/Node with `trivy-idea-rootfs.json`. This supplements, never replaces, the image scan. For patch confirmation rescan
old and new artifacts with the same Trivy/DB snapshot and scan parameters; keep a separate fresh snapshot for updated
advisories. The delta uses class, type, advisory ID, package, installed version, PURL and path with multiplicities, not
image tags or layer/fingerprint IDs. Version/path/PURL/alias changes appear as removal and addition; retained keys
with score/label/status/fix/source changes are shown separately. A row no longer observed is **not** proof of a fix;
check changed detection, DB/aliases, package/file coverage and vendor evidence.

## Validation and limits

The six offline tests (`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s spikes/java25/security -v`) cover the
threshold boundary/conflict, unscored labels/vectors, real zero, invalid scores, missing targets and delta behavior.
The saved reports reproduced the counts above and the empty `fs` report was rejected. A repeat scan of the existing
local wrapper with the cached DB snapshot (private disk-backed cache) matched all 625 rows and triage fields. A repeat
Sonar image scan exceeded the local command budget; this note uses the complete saved Sonar report, not that attempt.
No new IDE build or Sonar application execution was performed here. Native coverage, complete CycloneDX/OSV validation,
license review, trusted CVSS gate policy and current-image disposition remain open. No release, CI, or consumer changes.
