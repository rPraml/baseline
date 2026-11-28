# Java 25 IntelliJ formatter image — local GHCR candidate

**Do not publish.** This `linux/amd64` candidate contains the complete IntelliJ IDEA **Community 2025.2.6.5** Linux distribution (build **IC-252.28539.166**), including its plugins and JetBrains Runtime (JBR), plus the sibling `style/baseline-java.xml`. It is not the earlier wrapper that mounted the vendor IDE. No vendor bytes or scanner reports are checked in. Neither distribution rights nor security clearance have been granted.

## Version choice and build inputs

JetBrains' [release feed](https://data.services.jetbrains.com/products/releases?code=IIU,IIC&latest=true&type=release) on 2026-11-28 listed unified **2026.3.0.1**, build **263.7307.353**. The [Linux archive](https://download.jetbrains.com/idea/idea-2026.3.0.1.tar.gz) resolved (1,664,140,391 bytes); its [official SHA-256 file](https://download.jetbrains.com/idea/idea-2026.3.0.1.tar.gz.sha256) reported `def869cc0109273f5a144ac669c739029e9bd5178d137213b8d15298c0055858`. The `IIC` latest entry points to the first unified release **2025.3**, build **253.28294.334**, not a new Community-only tarball ([official SHA-256](https://download.jetbrains.com/idea/idea-2025.3.tar.gz.sha256)). These were metadata/checksum lookups, not byte verification or runtime tests of unified builds.

JetBrains [explains](https://blog.jetbrains.com/idea/2025/12/intellij-idea-unified-distribution-plan/) that from 2025.3 the same installer contains free and subscription features. Free use is not a redistribution grant for the whole payload. Its [Toolbox terms](https://www.jetbrains.com/legal/docs/toolbox/license/) restrict distribution of Products and distinguish specifically authorized Redistributable Products with further conditions. No grant covering this particular unified Linux archive in GHCR was established. **This blocks the unified candidate**, including use of a private registry as a workaround. The known Community archive in `~/.cache/baseline-spike` was used instead; no full IDE download was needed. The [Community release feed](https://data.services.jetbrains.com/products/releases?code=IIC&type=release) associates the version with build `252.28539.166`; the [official SHA-256](https://download.jetbrains.com/idea/ideaIC-2025.2.6.5.tar.gz.sha256) matches `vendor.sha256`. The build verified the cached bytes and the extracted `build.txt`.

`Dockerfile` pins the Debian Trixie slim OCI index (`sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0`; amd64 manifest `sha256:ab3b3c8c5159eebfca4376430132d53c4d425f869c765ecbe47177a030da575d`). `debian-packages.txt` pins the added Debian packages, including transitives; other packages come from the pinned base. The known formatter package set includes `libext2fs-dev` because the vendor launcher stack looks up unversioned `libe2p.so`; reducing that dependency set was not part of this validation. APT still uses signed live Debian repositories: removed versions can make the build fail rather than float to a new version. A retained, signed snapshot and a resolved package-inventory diff belong in release automation; byte-for-byte rebuilds were not established here.

From the repository root, with Docker BuildKit (the context must be `spikes/java25`, not `image/`):

```sh
spike=spikes/java25
cache=$HOME/.cache/baseline-spike
image=baseline-java25-formatter:0.1.0-idea.2025.2.6.5
mkdir -p "$cache/round9-archive"
ln -f "$cache/ideaIC-2025.2.6.5.tar.gz" "$cache/round9-archive/"
docker buildx build --platform linux/amd64 --load -t "$image" \
  --build-arg ARCHIVE_SOURCE=vendor_archive \
  --build-context vendor_archive="$cache/round9-archive" \
  -f "$spike/image/Dockerfile" "$spike"
"$cache/hadolint" "$spike/image/Dockerfile"
bash "$spike/image/smoke.sh" "$image"
```

Without the two archive-context options, the separate `download` stage fetches the same vendor URL with BuildKit `ADD --checksum` (not exercised with a full network download). Both paths feed the read-only archive into the `install` stage, which verifies `vendor.sha256` before extraction. The runtime gets exactly one unpacked IDE layer, not the tarball or download/build layers, and verifies `style.sha256` after copying the sibling XML. `check` (default) invokes the vendor formatter's dry run on `*.java` recursively under `/work`; `write` formats in place. The default UID/GID is `65534:65534`. Use a readable checkout for `check`; for `write` use the non-root checkout owner's UID/GID. See `smoke.sh` for an offline, read-only-root-filesystem invocation with writable temporary state. This is a formatting check, not a Java compiler, and does not replace the separate import and hard-margin checks in the Java spike; callers should scope `/work` to intended sources rather than the whole repository.

## Local measurement and security evidence

Final local image ID: `sha256:65218d5345ce2013369b8e8c328bd22ccc871c07d0c21a7c4892c024198e92ba` (Docker config ID, not a GHCR manifest digest). Docker reports **3,742,638,128 bytes** (3.49 GiB) uncompressed, including one 3.63 GB IDE layer. The initial cached-archive build took **269.4 s**; fixing the JVM's `/nonexistent` home took **3.6 s** with cached layers. The final image rebuild with the security update and formatted launcher took **122.73 s**, using the same cached vendor archive. Runtime `dpkg-query` confirmed `libzstd1=1.5.7+dfsg-1+deb13u1`.

The cached vendor gzip is **1,212,795,755 bytes** (1.13 GiB). The pinned `amd64` Debian registry layer is **29,842,182 compressed bytes** (28.46 MiB). These are input sizes, not the candidate's GHCR pull size. The local Docker driver cannot export OCI directly. Estimate a completely cold pull from the actual layer tar streams, excluding small config and manifest blobs. Local gzip level 6 totaled **1,254,644,567 bytes (1.17 GiB)**, including **1,212,668,561 bytes** for the IDE layer. Use final OCI descriptor lengths before release. No registry transfer was made.

```sh
docker image save -o "$cache/r9-final-image.tar" "$image"
python3 "$spike/image/measure_layers.py" "$cache/r9-final-image.tar"
```

On the final image the offline read-only smoke test accepted both canonical fixtures in **11.28 s** and rejected the deliberately misformatted Java 25 constructor in **11.42 s** (exit 1; no byte changes in check mode). Write restored the canonical Java 25 bytes in **8.61 s**; recheck passed in **6.07 s**, and a second write in **6.14 s** left both files byte-identical. Each invocation started with empty IDE state. These are local wall times, not CI measurements.

Hadolint **2.15.1**, BuildKit `--check`, ShellCheck **0.10.0** and shfmt **3.8.0** passed without exemptions. This command inventories vulnerabilities across the full local image with no severity or fixability filter; it is not a passing security gate just because the inventory exits zero:

```sh
mkdir -p "$cache/round9-tmp"
TMPDIR="$cache/round9-tmp" "$cache/trivy/trivy" --cache-dir "$cache/trivy-cache" image \
  --input "$cache/r9-final-image.tar" --skip-db-update --skip-java-db-update --offline-scan --timeout 5m \
  --scanners vuln --list-all-pkgs --format json --output "$cache/r9-final-formatter.json"
"$cache/trivy/trivy" convert --format cyclonedx \
  --output "$cache/r9-final-formatter.cdx.json" "$cache/r9-final-formatter.json"
```

Trivy **0.76.2**, cached vulnerability DB updated `2026-11-28T13:03:49Z`, Java index `2026-11-28T00:57:53Z`. See the [triage report](../security/README.md) for classification (751 rows, 237 at CVSS ≥7, 50 unscored) and remaining blockers. Trivy produced a CycloneDX 1.7 inventory with 727 component records and SPDX-mapping warnings for several CDDL/GPL and LGPL strings. OSV and the license allowlist were not validated. Offline discovery may miss shaded/unidentified components and bundled JBR, Chromium, native and JS libraries; the derived SBOM is diagnostic, not a verified complete release inventory. No CVE exception or gate relaxation is proposed.

## License review — incomplete, blocking redistribution

| Payload | Evidence and release work still required |
| --- | --- |
| Community IDE | Top-level `LICENSE.txt` (Apache-2.0) and `NOTICE.txt` remain intact. Use the [IntelliJ Community source repository](https://github.com/JetBrains/intellij-community) as a starting point to confirm exact binary-to-source correspondence; preserve notices and attribution. That license is not blanket coverage for the distribution. |
| Bundled plugins, libraries and assets | `license/third-party-libraries.json` lists 1,851 entries (not 1,851 unique verified shipped components); the tree retains the HTML inventory, launcher notices, JavaHelp, Javolution, Saxon and YourKit notices. Map the inventory to actual shipped native, Java and web payloads, and inspect individual terms. Examples: LGPL JetBrains forks of LanguageTool and Trove4j; EPL/CDDL/MPL terms; CC/OFL attribution and font requirements; the `JSON License`, YourKit's file-specific grant, and the custom entry for `colors` 0.6.2 need explicit review. An inventory entry alone does not settle the obligation or even prove the component ships. |
| JBR / JCEF and native dependencies | `jbr/release`: `JBR-21.0.9+10-1038.91-jcef` and JCEF `122.1.9.1060+g33f6357`; retain `jbr/legal/` (OpenJDK GPLv2 with Classpath Exception and module-specific notices). Start with the [JetBrains Runtime source repository](https://github.com/JetBrains/JetBrainsRuntime); verify exact corresponding source, patches, applicable source provision and notices for the JBR and bundled native components, including JCEF/Chromium. The exception does not remove JBR's own obligations. |
| Debian (base and extra packages), style and wrapper | Use the final `dpkg-query` manifest and `/usr/share/doc/*/copyright` to match source packages, fonts and other binary notices. Verify Debian corresponding-source obligations route by package; confirm the repository's own distribution terms for the wrapper and style before attaching a release license. Do not label the whole OCI image Apache-2.0. |

Keep original notices and produce an approved component/license/source inventory and attribution/source delivery plan for the actual released digest. If a component or term cannot be resolved, stop; fall back to fetching the verified upstream archive in CI without mirroring or choose another owner-approved distribution.

## Proposed GHCR/update design (not implemented)

- Publish only after owner approval of license/source obligations, fresh complete SBOM/OSV and Trivy results, and individual CVE decisions (including unscored findings). Use `ghcr.io/<owner>/baseline-java25-formatter:<baseline-version>-idea.<vendor-version>`, no `latest`; link source/revision OCI metadata, and pin consumers to the verified `@sha256:…` manifest digest. Do not repoint a released version tag. One architecture initially; validate each future architecture's vendor archive, JBR and fixtures separately.
- Periodic unprivileged update PRs: Dependabot (Docker digest and CI action SHAs where supported); a dedicated metadata check for the JetBrains feed and signed Debian package indices. Propose version, build, URL, independently checked vendor checksum and checksum lock changes together; attach package and SBOM diffs, size/timing deltas, license changes and security findings. A distribution/terms change is a manual hold, not a routine bump. Schedule both regular and urgent security refreshes; no auto-merge or silent gate changes.
- In trusted CI, build once to an OCI artifact; smoke-test, lint, scan and review the exact candidate, including the final compressed manifest and per-layer sizes. Only a protected approved release job gets `packages: write` and signing/attestation permissions. Promote those same verified bytes without rebuilding; attach CycloneDX SBOM, provenance and Cosign signature to the digest. Never export intermediate IDE/cache layers to shared infrastructure without clearance. Cache verified final layers by digest where permitted; measure cold pulls and warm runs on the intended runner before adoption.
