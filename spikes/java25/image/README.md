# Java 25 IntelliJ formatter image — superseded historical experiment

> Historical evidence. [Current standards](../../../STANDARDS.md) supersede these policies and commands. The previous implementation is available at [the pre-#24 revision](https://github.com/rPraml/baseline/tree/fcacba0f0082134c1473f9a99ad767f52e23ee21).

**Do not build for adoption or publish.** The [official JetBrains strategy](../../../profiles/java.md#compatibility-spike-decisions-round-9)
at main `6ae1e6d` supersedes this self-packaged candidate. Use the [official Qodana probe](../qodana/README.md)
for the current experiment. The Dockerfile, policy controls and measurements below are retained as historical evidence.

**Historical scope.** The shared scheme and `style.sha256` were updated later for XML formatting; the historical
image used scheme SHA-256 `b84e50cafb16a71e41d29668826715a09aba6a86c79475cdd5e5a40d8fa82f86`. These later source
changes are not evidence of a rebuild or security clearance. This `linux/amd64` candidate contains the complete IntelliJ IDEA **Community 2025.2.6.5** Linux distribution (build **IC-252.28539.166**), including its plugins and JetBrains Runtime (JBR), plus the sibling `style/baseline-java.xml`. It is not the earlier wrapper that mounted the vendor IDE. No vendor bytes or scanner reports are checked in. Neither distribution rights nor security clearance have been granted.

## Version choice and build inputs

JetBrains' [release feed](https://data.services.jetbrains.com/products/releases?code=IIU,IIC&latest=true&type=release) on 2026-11-28 listed unified **2026.3.0.1**, build **263.7307.353**. The [Linux archive](https://download.jetbrains.com/idea/idea-2026.3.0.1.tar.gz) resolved (1,664,140,391 bytes); its [official SHA-256 file](https://download.jetbrains.com/idea/idea-2026.3.0.1.tar.gz.sha256) reported `def869cc0109273f5a144ac669c739029e9bd5178d137213b8d15298c0055858`. The `IIC` latest entry points to the first unified release **2025.3**, build **253.28294.334**, not a new Community-only tarball ([official SHA-256](https://download.jetbrains.com/idea/idea-2025.3.tar.gz.sha256)). These were metadata/checksum lookups, not byte verification or runtime tests of unified builds.

JetBrains [explains](https://blog.jetbrains.com/idea/2025/12/intellij-idea-unified-distribution-plan/) that from 2025.3 the same installer contains free and subscription features. Free use is not a redistribution grant for the whole payload. Its [Toolbox terms](https://www.jetbrains.com/legal/docs/toolbox/license/) restrict distribution of Products and distinguish specifically authorized Redistributable Products with further conditions. No grant covering this particular unified Linux archive in GHCR was established. **This blocks the unified candidate**, including use of a private registry as a workaround. The known Community archive in `~/.cache/baseline-spike` was used instead; no full IDE download was needed. The [Community release feed](https://data.services.jetbrains.com/products/releases?code=IIC&type=release) associates the version with build `252.28539.166`; the [official SHA-256](https://download.jetbrains.com/idea/ideaIC-2025.2.6.5.tar.gz.sha256) matches `vendor.sha256`. The build verified the cached bytes and the extracted `build.txt`.

`Dockerfile` pins the Debian Trixie slim OCI index (`sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0`; amd64 manifest `sha256:ab3b3c8c5159eebfca4376430132d53c4d425f869c765ecbe47177a030da575d`). It refreshes signed official Debian package indexes (`APT::Update::Error-Mode=any` makes failed refreshes fatal), upgrades inherited packages with `apt-get --with-new-pkgs upgrade -y` (which does not remove installed packages), and installs named dependencies without individual version pins. `libext2fs-dev` is retained because the vendor launcher looks up unversioned `libe2p.so`. Repository changes may affect independent Docker rebuilds; the candidate's measured inventory is not a build lock. Build once and promote the same verified digest. This policy does not affect Java artifact reproducibility.

The [owner-approved policy](../../../profiles/web.md#container-security-update-policy-owner-approved) permits `DL3008` only on the runtime APT instruction in `image/Dockerfile`, where installing current versions is deliberate. No global lint suppression, unrelated rule exception, or CVE waiver is used. Revisit the directive if that installation strategy or policy changes.

From the repository root, with Docker BuildKit (the context must be `spikes/java25`, not `image/`):

```bash
set -euo pipefail
spike=spikes/java25
cache=$HOME/.cache/baseline-spike
image=baseline-java25-formatter:0.1.1-idea.2025.2.6.5
mkdir -p "$cache/round9-archive"
ln -f "$cache/ideaIC-2025.2.6.5.tar.gz" "$cache/round9-archive/"
docker buildx build --no-cache --platform linux/amd64 --load -t "$image" \
  --build-arg ARCHIVE_SOURCE=vendor_archive \
  --build-context vendor_archive="$cache/round9-archive" \
  -f "$spike/image/Dockerfile" "$spike"
"$cache/hadolint" "$spike/image/Dockerfile"
bash "$spike/image/smoke.sh" "$image"
```

Without the two archive-context options, the separate `download` stage fetches the same vendor URL with BuildKit `ADD --checksum` (not exercised with a full network download). Both paths feed the read-only archive into the `install` stage, which verifies `vendor.sha256` before extraction. The runtime gets exactly one unpacked IDE layer, not the tarball or download/build layers, and verifies `style.sha256` after copying the sibling XML. `check` (default) invokes the vendor formatter's dry run on `*.java` recursively under `/work`; `write` formats in place. The default UID/GID is `65534:65534`. Use a readable checkout for `check`; for `write` use the non-root checkout owner's UID/GID. See `smoke.sh` for an offline, read-only-root-filesystem invocation with writable temporary state. This is a formatting check, not a Java compiler, and does not replace the separate import and hard-margin checks in the Java spike; callers should scope `/work` to intended sources rather than the whole repository.

## Local evidence and reproduction

The final `0.1.1` candidate is `linux/amd64`, local Docker config ID
`sha256:857ca40b41b3c66c5b5f11e41f4fe305b36198b7a95f491ee75140445a5d8acf` (not a GHCR manifest digest).
The uncached build took **149.080 s**, using the verified local archive and cached base blob; Docker reports
**3,744,602,598 bytes** uncompressed. One preliminary uncached build was repeated after independent review
identified the need to make a partial APT index refresh fatal. The final build refreshed the official repositories
and reported zero packages left unupgraded. A network-disabled control failed the strict refresh with exit **100**.

The [installed package inventory](installed-packages.tsv) is the exact `dpkg-query` output for the final image,
normalized and sorted with binary versions, source versions and architecture (108 installed packages, SHA-256
`8e407a28e4975ac57d1ce213d0b118b2e71d2ddf1744f33c5d9f8833fa435f32`). The pinned base had 78 installed packages.
The build added 30, removed none, and refreshed these inherited packages:

| Package | Pinned base | Final candidate |
| --- | --- | --- |
| `libzstd1` | `1.5.7+dfsg-1` | `1.5.7+dfsg-1+deb13u1` |
| `login.defs`, `passwd` | `1:4.17.4-2` | `1:4.17.4-2+deb13u1` |

Compared with the earlier individually pinned `0.1.0` candidate (which already had the zstd fix), the only
inventory changes were the two `shadow` binaries. The inventory and SBOM are evidence, not inputs to APT.

Final image smoke test by config ID: offline, non-root, read-only check of two canonical Java files **6.121 s**;
misformatted Java 25 rejected with exit 1 in **5.966 s** without changing bytes; repair **6.193 s**; recheck
**6.114 s**; second write (byte-identical) **5.930 s**. These are local timings, each with fresh IDE state.
Hadolint 2.15.1, BuildKit `--check`, ShellCheck 0.10.0 and shfmt 3.8.0 passed against the final sources.
Removing just the approved directive in a temporary lint control made Hadolint fail with `DL3008`.

To regenerate the Debian inventory, run the following; use the same command on the pinned base for comparison:

```bash
set -euo pipefail
export LC_ALL=C
id=$(docker image inspect --format '{{.Id}}' "$image")
{
  printf 'package\tarchitecture\tversion\tsource_package\tsource_version\n'
  docker run --rm --network=none --read-only --user 65534:65534 --cap-drop=ALL \
    --security-opt=no-new-privileges --entrypoint dpkg-query "$id" -W \
    '-f=${db:Status-Status}\t${Package}\t${Architecture}\t${Version}\t${source:Package}\t${source:Version}\n' \
    | awk -F '\t' '$1 == "installed" {sub(/^[^\t]*\t/, ""); print}' | sort
}
```

The previous individually pinned `0.1.0` image's estimated cold pull was **1.17 GiB** (local gzip layer streams, not a registry transfer). The unchanged verified vendor gzip is **1,212,795,755 bytes**. The new build used the local archive, not a second network download. The local `measure_layers.py` helper can estimate gzip size from an uncompressed `docker image save` archive; actual OCI pull/hosted-runner benchmarks are tracked in [#12](https://github.com/rPraml/baseline/issues/12).

Trivy inventory is not a passing security gate. This local reproduction asks Trivy to check for both DB updates, then scans with a frozen current snapshot, with no vulnerability/severity/fixability exemptions:

```bash
set -euo pipefail
out="$cache/followup-final"
mkdir -p "$out/tmp"
export TMPDIR="$out/tmp"
trivy_local() { "$cache/trivy/trivy" --config /dev/null --cache-dir "$cache/trivy-cache" "$@"; }
trivy_local image --download-db-only
trivy_local image --download-java-db-only
id=$(docker image inspect --format '{{.Id}}' "$image")
trivy_local image --image-src docker --ignorefile /dev/null --skip-db-update --skip-java-db-update \
  --offline-scan --timeout 5m --scanners vuln --list-all-pkgs --format json --output "$out/formatter.json" "$id"
trivy_local convert --format cyclonedx --output "$out/formatter.cdx.json" "$out/formatter.json"
```

See the [triage report](../security/README.md) for classifier inputs, observations and remaining blockers. OSV and the license allowlist were not validated. Offline discovery may miss shaded/unidentified components and bundled JBR, Chromium, native and JS libraries; the derived SBOM is diagnostic, not a verified complete release inventory. No CVE exception or gate relaxation is proposed.

## License review — incomplete, blocking redistribution

| Payload | Evidence and release work still required |
| --- | --- |
| Community IDE | Top-level `LICENSE.txt` (Apache-2.0) and `NOTICE.txt` remain intact. Use the [IntelliJ Community source repository](https://github.com/JetBrains/intellij-community) as a starting point to confirm exact binary-to-source correspondence; preserve notices and attribution. That license is not blanket coverage for the distribution. |
| Bundled plugins, libraries and assets | `license/third-party-libraries.json` lists 1,851 entries (not 1,851 unique verified shipped components); the tree retains the HTML inventory, launcher notices, JavaHelp, Javolution, Saxon and YourKit notices. Map the inventory to actual shipped native, Java and web payloads, and inspect individual terms. Examples: LGPL JetBrains forks of LanguageTool and Trove4j; EPL/CDDL/MPL terms; CC/OFL attribution and font requirements; the `JSON License`, YourKit's file-specific grant, and the custom entry for `colors` 0.6.2 need explicit review. An inventory entry alone does not settle the obligation or even prove the component ships. |
| JBR / JCEF and native dependencies | `jbr/release`: `JBR-21.0.9+10-1038.91-jcef` and JCEF `122.1.9.1060+g33f6357`; retain `jbr/legal/` (OpenJDK GPLv2 with Classpath Exception and module-specific notices). Start with the [JetBrains Runtime source repository](https://github.com/JetBrains/JetBrainsRuntime); verify exact corresponding source, patches, applicable source provision and notices for the JBR and bundled native components, including JCEF/Chromium. The exception does not remove JBR's own obligations. |
| Debian (base and extra packages), style and wrapper | Use the final `dpkg-query` manifest and `/usr/share/doc/*/copyright` to match source packages, fonts and other binary notices. Verify Debian corresponding-source obligations route by package; confirm the repository's own distribution terms for the wrapper and style before attaching a release license. Do not label the whole OCI image Apache-2.0. |

Keep original notices and produce an approved component/license/source inventory and attribution/source delivery plan for the actual released digest. If a component or term cannot be resolved, stop; fall back to fetching the verified upstream archive in CI without mirroring or choose another owner-approved distribution.

## Historical GHCR/update design (superseded, not implemented)

- Publish only after owner approval of license/source obligations, fresh complete SBOM/OSV and Trivy results, and individual CVE decisions (including unscored findings). Use `ghcr.io/<owner>/baseline-java25-formatter:<baseline-version>-idea.<vendor-version>`, no `latest`; link source/revision OCI metadata, and pin consumers to the verified `@sha256:…` manifest digest. Do not repoint a released version tag. One architecture initially; validate each future architecture's vendor archive, JBR and fixtures separately.
- Daily unprivileged **Renovate** proposals: Docker base digest, Maven/npm and Actions pins where applicable, plus a custom IntelliJ manager proposing version, build, URL and independently verified upstream SHA-256 together. A distribution or terms change requires manual review. Do not generate default APT version pins or enable autonomous merge.
- Daily trusted **uncached rebuild**: refresh official APT indexes and upgrade inherited packages even when no source pins change. Record the installed package versions in the CycloneDX SBOM and attach package, SBOM, license, size and timing diffs; run formatter checks, lint, Trivy, OSV and applicable license gates. Notify on actionable findings and failed checks. A rebuild does not publish or silently advance a consumer.
- Daily **published-digest rescan** (when a digest exists): scan the exact published digest against refreshed vulnerability data without rebuilding or retagging it. Report new/changed findings and scanner errors; rescan plus rebuild are complementary. No published digest exists for this spike. Production implementation belongs to [#9](https://github.com/rPraml/baseline/issues/9) and [#3](https://github.com/rPraml/baseline/issues/3).
- In trusted CI, build once to an OCI artifact; smoke-test, lint, scan and review the exact candidate, including the final compressed manifest and per-layer sizes. Only a protected approved release job gets `packages: write` and signing/attestation permissions. Promote those same verified bytes without rebuilding; attach CycloneDX SBOM, provenance and Cosign signature to the digest. Never export intermediate IDE/cache layers to shared infrastructure without clearance. Cache verified final layers by digest where permitted; measure cold pulls and warm runs on the intended runner before adoption.
