# Round 9: Maven 4 → Central Portal bundle (loopback only)

**Result:** Keep Maven 4 for the build and use a separately assembled Central Portal bundle as the candidate publishing path. A real Maven 4 build and a loopback contract test passed without running `deploy`, building again for upload, or contacting a live write endpoint. The test ZIP is deliberately **not publishable**.

## Supported Portal paths

Sonatype documentation reviewed 2026-11-28:

- [Publisher API](https://central.sonatype.org/publish/publish-portal-api/): `POST /api/v1/publisher/upload` on the Portal takes `multipart/form-data` with a single `bundle` file part (`application/octet-stream`, with a filename). The documented auth header is `Authorization: Bearer <base64(token-username:token-password)>`; base64 is encoding, not encryption. The optional `name` identifies the deployment. HTTP `201` returns a plain-text deployment ID, **not** confirmation of validation or publication.
- Set `publishingType=USER_MANAGED` explicitly. It stages a deployment for validation and a separate publish decision. `AUTOMATIC` can publish as soon as validation succeeds. The documented status operation is `POST /api/v1/publisher/status?id=<id>`; `VALIDATED` means awaiting publication, not `PUBLISHED`, and `FAILED` includes validation errors. This spike implements neither polling nor publish/drop operations.
- [Manual bundle upload](https://central.sonatype.org/publish/publish-portal-upload/) is the fallback using the same layout and bytes: sign in with a verified namespace, select **Publish Component**, enter a deployment name and choose the archive. Despite the button name, uploading starts validation; [publishing a validated deployment is a separate action](https://central.sonatype.org/publish/publish-portal-guide/). The manual docs specify one archive per upload, up to 1 GB, with one or more components. No UI steps were exercised here.
- The [Maven publishing plugin compatibility matrix](https://github.com/sonatype-nexus-community/central-publishing-maven-plugin#compatibility) says Maven 4 is unsupported: the lifecycle extension may let `deploy` succeed without uploading. Neither candidate path relies on that extension, Maven 3, or an OSSRH compatibility layer.

## Reproduce

Linux x86-64, Python 3.11+, and trusted tool distributions in `~/.cache/baseline-spike`. Use a credential-free shell. If the pinned tools from the [Java 25 spike](../README.md) are not already installed there, fetch the public archives and check the pins before extracting:

```bash
(
  set -e
  cache="$HOME/.cache/baseline-spike"
  mkdir -p "$cache"
  cd "$cache"
  mvn=apache-maven-4.0.0-rc-7
  jdk=zulu25.38.201-ca-jdk25.0.5.1-linux_x64
  curl -fsSL -o "$mvn-bin.tar.gz" "https://repo.maven.apache.org/maven2/org/apache/maven/apache-maven/4.0.0-rc-7/$mvn-bin.tar.gz"
  curl -fsSL -o "$jdk.tar.gz" "https://cdn.azul.com/zulu/bin/$jdk.tar.gz"
  printf '%s  %s\n' 17b886c0ffb7ec225e514afa8179b3143d855d196cfbb4607ece6272a9b4f51501a389438ab6841b393a4b1391a1b714f07f450daba1951f53f732b400338184 "$mvn-bin.tar.gz" | sha512sum --check -
  printf '%s  %s\n' fc7a3d9396b443134666b9cf7cd946b532dc1781f5350c725849ac50d16a7198 "$jdk.tar.gz" | sha256sum --check -
  tar xf "$mvn-bin.tar.gz"
  tar xf "$jdk.tar.gz"
)
```

From the repository root, run sequentially (the caches share a fixture GAV):

```bash
python3 spikes/java25/central/probe.py            # public dependency downloads, no upload to Central
python3 spikes/java25/central/probe.py --offline  # reuse Maven dependency cache, still clean build
```

Each invocation writes `maven.log`, the copied fixture and Surefire report, `verified-sha256.json`, and `central-bundle.zip` under a fresh `~/.cache/baseline-spike/central-round9/run-*`. `central-round9/repository` is the only Maven artifact cache used; cold means it did not yet exist. The probe gives Maven a minimal environment with launcher RC hooks disabled, plus empty settings and toolchains. Maven can download public dependencies on the first run; the upload client has no endpoint option, uses literal `127.0.0.1` on a port opened by the probe, and follows neither redirects nor proxies. It uses a fixed, non-secret dummy Bearer value solely to test header shape. Do not upload the result anywhere.

## Evidence and negative cases

1. One `clean install` runs the lifecycle through `verify` and installs to the isolated local repository. JUnit runs one test, unskipped. The binary JAR contains the same Java 25 non-preview class bytes as `target/classes`; the attachments contain real source and generated Javadoc. The binary, sources and Javadoc JAR bytes in the local repository equal the three `target` JARs. The POM to stage is Maven's installed **4.0.0 consumer POM** (checked for GAV and metadata), not the input 4.1.0 build POM or Maven's `-build.pom` copy.
2. Snapshot SHA-256 for those four files before packaging. Build a deterministic ZIP with the files under `example/invalid/baseline/central-loopback/1.0.0/`, with no wrapping folder or local Maven metadata. [Central requirements](https://central.sonatype.org/publish/requirements/) call for `.md5` and `.sha1`, allow `.sha256`/`.sha512`, and require detached OpenPGP `.asc` signatures on each primary file, not on checksum sidecars. Here we include `.md5`, `.sha1`, `.sha256` and clearly invalid `.asc` **placeholders**. MD5/SHA-1 are only format checks; the SHA-256 baseline is kept outside the archive and is not recomputed from the request.
3. Validate the ZIP locally, then POST its saved bytes to the synthetic receiver. The receiver checks route, dummy Bearer header, name, explicit `USER_MANAGED`, multipart file fields, exact ZIP entry set, sidecar contents, and the pre-packaging SHA-256 baseline. The probe checks both the `201` plain-text synthetic deployment ID and the receiver's digest of the entire accepted ZIP. No rebuild or resigning happens in the handoff.

| Negative request | Required local rejection |
| --- | --- |
| JAR changed, old checksums retained | `422`, sidecar mismatch |
| JAR changed, all checksums regenerated | `422`, mismatch against the pre-packaging SHA-256 baseline |
| A `.asc` slot removed | `422`, archive entry set mismatch |
| `AUTOMATIC`, omitted mode, duplicate/conflicting mode (separate cases) | `400`, explicit `USER_MANAGED` required |
| Wrong multipart file field name | `400`, invalid part |

These are local assertions, not claims about Portal rejection codes. In particular, Central documents that an omitted mode defaults to `USER_MANAGED`; the probe rejects omission to enforce an explicit release choice. Failure status **and** diagnostic must match, and only the positive ZIP can be accepted.

## Timings and reproducibility

2026-11-28, Linux x86-64, Xeon E3-1225 v5, Python 3.13.5, Maven 4.0.0-rc-7 and Zulu 25.0.5.1+2-LTS. Local wall-clock seconds, not CI performance; preinstalled tool provisioning excluded. Each build ran in a separate workspace.

| Step | Cold (empty Maven cache, online) | Warm offline (three runs) |
| --- | ---: | ---: |
| `clean install` (includes `verify`) | 30.394 | 23.350 / 19.371 / 13.624 |
| SHA-256 manifest, ZIP, repeat packaging and preflight | 0.192 | 0.009 / 0.004 / 0.005 |
| Positive loopback POST + receiver validation | 0.009 | 0.010 / 0.010 / 0.010 |
| Entire probe including negatives | not timed | 23.665 / 19.720 / 13.836 |

All four manifests were byte-identical, as were the 118,618-byte ZIPs (SHA-256 `3fba4c2d32c1cb3fbc91af70081176eb21346c347229d10efa10e0ae002cb26b`). This is same-host, fixed-tool evidence for unsigned fixture bytes and deterministic packaging, not a cross-host or signed-artifact guarantee. The independent-review rerun with RC hooks disabled took 13.658 s for the Maven step, produced the same ZIP digest and passed all seven rejection checks. AI cost and CI runner cost were not measured.

## What remains before a release

- This does not validate Central authentication, namespace ownership, live validation, scheduling, acceptance, retries, or the manual UI. It is a single-module JAR fixture, not evidence for Maven parents, Spring Boot BOMs, reactors, SBOM attachments, or the full Baseline quality gates. The loopback server is a bounded test double, not a production validator or large-file client.
- No keys were created or used. A trusted release job must make and verify real ASCII-armored detached [OpenPGP signatures](https://central.sonatype.org/publish/requirements/gpg/) on the exact verified POM and JAR bytes and ensure the public signing key is discoverable as required by Central. Sigstore/provenance is separate from, not a replacement for, Central's OpenPGP requirement. Signing must not require rebuilding or mutating those files; signed ZIP reproducibility was not tested.
- Before any live trial, verify the real namespace and complete metadata, license, release gates, SBOM, signatures and provenance. Bind the artifact digest manifest to trusted build evidence/attestation across CI jobs (the local JSON is not authenticated). Keep signing material and Portal tokens out of untrusted build jobs and logs. Obtain owner approval for any live upload and for publication; keep `USER_MANAGED` and require verified status and human approval before release. No CI, policy, or release changes were made here.
