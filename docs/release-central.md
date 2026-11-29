# Baseline 0.1.0: Central release runbook (#11)

The first release contains `dev.praml:baseline-parent:0.1.0`, `dev.praml:baseline-spring-boot-parent:0.1.0`, and
`dev.praml:baseline-checkstyle:0.1.0`. No fixture or reactor aggregator ships. Publish 1.0.0 only after the successful
productive pi-bridge pilot. This preparation is **not** permission to tag, upload, publish or modify a consumer.

## Central contract (official docs checked 2026-11-29)

- [Namespace verification](https://central.sonatype.org/register/namespace/): the owner must verify `dev.praml` in
  Central Publisher Portal (use the Portal-provided DNS TXT challenge for `praml.dev`) and confirm publishing access.
  A GitHub namespace is not sufficient. Namespace ownership and Portal account/token access were not verified here.
- [Artifact requirements](https://central.sonatype.org/publish/requirements/): GAV, packaging (defaults to `jar`), name,
  description, project URL, license, developer and SCM metadata. The two `pom` artifacts need no source or Javadoc JARs.
  The Checkstyle JAR ships its actual XML as sources and a `README.md` documentation JAR (no Java API; Central allows
  a documentation placeholder for such artifacts). Include MD5 and SHA-1 file checksums (also SHA-256/512 here) and
  detached ASCII-armored OpenPGP signatures on every POM/JAR; do not sign checksums or add checksums to signatures.
- [OpenPGP instructions](https://central.sonatype.org/publish/requirements/gpg/): configure a dedicated signing-capable
  primary key and distribute its public key on a supported keyserver. This pipeline follows Central's primary-key
  guidance and deliberately rejects signatures from other keys, including subkeys.
- [Bundle layout](https://central.sonatype.org/publish/publish-portal-upload/) and [Publisher API](https://central.sonatype.org/publish/publish-portal-api/):
  one ZIP at Maven repository root layout (six payload files plus sidecars); upload the `bundle` multipart file with
  Bearer Portal token and **explicit `USER_MANAGED`**. HTTP 201 means upload accepted, not `VALIDATED` or `PUBLISHED`.
  Central's [Maven plugin compatibility matrix](https://github.com/sonatype-nexus-community/central-publishing-maven-plugin#compatibility)
  does not support Maven 4. This pipeline uses Maven 4 for the build, then the Portal bundle API; no Maven 3, `deploy`,
  OSSRH compatibility service, POM flattening, publishing extension or inherited publishing configuration.

## Local validation (no credentials, no upload)

From a clean checkout with JDK 25, Bash, Python 3.11+, GnuPG, the checksum-pinned `./mvnw` and public Maven Central access:

```bash
work=$(mktemp -d)
bash scripts/rehearse-central-release "$work/rehearsal"
```

This builds twice from the same archived Git commit and explicit epoch timestamp, in separate empty Maven repositories.
It checks the exact versioned **installed consumer POMs**, not `-build.pom` or the original Boot checkout relative path.
Standalone named Java and Boot fixtures verify against a staged file repository, a fresh Maven cache, and public
Central for third-party dependencies. This exercises both parents, the inherited Checkstyle plugin dependency and
consumer-selected Boot BOM/plugin version. The fixtures neither need credentials nor install the release products into
the consumer cache beforehand. Consumers should explicitly set their own project/license/SCM/developer metadata rather
than rely on Maven's parent inheritance. This is not permission to update any existing consumer.

The rehearsal compares the POMs, JARs and three per-product CycloneDX SBOMs byte-for-byte (same inputs/toolchain).
It signs with a disposable primary key and preflights the ZIP with only its public key. **Never upload** its ZIP.
Release signing time is not held fixed, so no claim of reproducibility for `.asc` or a newly signed ZIP. Publish/promote
only the single validated signed ZIP. The three product SBOMs describe product coordinates and ordinary Maven dependency
scope (no application graph is shipped). The separate Deep fixture inventory/checks cover the tested consumer graphs;
product SBOMs are not a claim to enumerate every dependency that arbitrary consumers elect to use.

## Owner setup (only after #12; not performed by the PR)

1. Complete [trusted repository protection](repository-protection.md). Confirm the independent required PR checks,
   including actual Boot native runtime evidence, and the approved release commit on `main`. Do not use production
   credentials until both environments already enforce the documented controls. Keep repository-level release secrets empty.
2. Verify the Portal namespace and confirm the three versions are not already published/staged. Generate a short-lived
   Portal user token in the Portal. A Portal user token can carry publication authority; `USER_MANAGED` and the absence
   of a publish step are workflow controls, not a token scope. Provision it only for the approved staging window and
   revoke it/remove the two environment secrets after upload, before separate human publication. Set the environment
   secrets from a trusted owner workstation (the `gh secret set`
   prompts accept values interactively; never type credentials into a command line or enable `set -x`):

   ```bash
   gh secret set CENTRAL_TOKEN_USERNAME -R rPraml/baseline --env central-staging
   gh secret set CENTRAL_TOKEN_PASSWORD -R rPraml/baseline --env central-staging
   ```

3. Prepare a passphrase-protected release-specific OpenPGP key (RSA 3072 with signing on the primary key). Substitute
   your public release identity and the 40-character uppercase primary fingerprint. Back up the key and revocation
   certificate securely and plan rotation. Check public rediscovery in a separate temporary keyring before staging:

   ```bash
   gpg --quick-generate-key 'YOUR RELEASE IDENTITY <YOUR PUBLIC RELEASE EMAIL>' rsa3072 sign 1y
   gpg --list-secret-keys --fingerprint
   fingerprint=YOUR_FULL_UPPERCASE_PRIMARY_FINGERPRINT
   gpg --keyserver hkps://keyserver.ubuntu.com --send-keys "$fingerprint"
   keycheck=$(mktemp -d)
   gpg --homedir "$keycheck" --keyserver hkps://keyserver.ubuntu.com --recv-keys "$fingerprint"
   gpg --homedir "$keycheck" --fingerprint "$fingerprint"
   rm -rf "$keycheck"
   # Bash; pinentry will prompt for the key passphrase. Do not save the exported key to disk.
   set -o pipefail
   gpg --armor --export-secret-keys "$fingerprint" |
     gh secret set BASELINE_GPG_PRIVATE_KEY -R rPraml/baseline --env release-signing
   gh secret set BASELINE_GPG_PASSPHRASE -R rPraml/baseline --env release-signing
   gh variable set BASELINE_GPG_FINGERPRINT -R rPraml/baseline --env release-signing --body "$fingerprint"
   ```

## Build once, approve twice, publish separately

1. Owner dispatches **Baseline Central release preparation** on `main` with reviewed full SHA for input `commit`.
   Both switches default to false (no key or Portal token). For the actual staging run, set both `sign_bundle=true`
   and `upload_bundle=true` only after explicit owner authorization. A sign-only run is possible; do not start
   another run to promote its bundle. If later authorized, use the Portal's manual bundle upload on that very ZIP.
2. The workflow binds SHA and epoch timestamp, runs Deep (coverage, PIT, SBOM/license/OSV and Gitleaks), and builds the
   release payload **once**. The separate `release-signing` reviewer checks source SHA, prior native/compatibility and
   rehearsal evidence, and green Deep/build checks. Approve to sign the immutable same-run build artifact. No Maven
   execution in signing or staging. Produced artifact: `signed-central-bundle` (ZIP, manifest, three SBOMs and hashes).
   GitHub attests the manifest and ZIP, binding the checked transfer to the workflow and source commit.
3. Independently approve `central-staging` only when authorized for live upload. Before approval, check run/ref,
   ZIP SHA-256, signing key, and the attested manifest/SBOM evidence; save the exact signed artifact outside the
   workflow retention window. Staging verifies provenance and current `main` then sends that ZIP once. Record full
   commit, run ID, ZIP hash, signing fingerprint and Portal deployment ID. If it times out or fails, inspect the Portal
   for an existing deployment before any retry. Do not rebuild or blindly start another deployment.
4. Owner checks the deployment in the Portal. `VALIDATED` is required. `FAILED`, missing key, unexpected coordinates
   or any mismatch block release. Only after **separate explicit human publication approval**, publish that same
   deployment via Portal UI. Create/push the signed annotated release tag `v0.1.0` on the approved commit only with
   explicit authorization. Retain the SBOMs, manifest, signatures/provenance and other release evidence with the release.
5. Once all six payloads are visible on public Central, check exact digests and run the standalone consumers using a
   clean repository and public Central only (no Portal or local install). From the approved source commit:

   ```bash
   python3 -B scripts/central_release.py resolve-central --commit "$(git rev-parse HEAD)" \
     --directory /absolute/path/to/downloaded/signed-central-bundle
   ```

No live API or Portal UI validation, public resolution of `0.1.0`, production signing, tag or GitHub release was
performed by this preparation. Removing either approval or using `AUTOMATIC` is not an acceptable workaround.
