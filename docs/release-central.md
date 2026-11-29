# Owner runbook: Central 0.1.0 (#11)

**No upload or publication is authorized by this runbook.** The only release operation in Actions is an offline rehearsal with an ephemeral test key. There are no credentialed release jobs. Use an owner-controlled workstation and keep the Central account/token and signing key out of agent environments and CI. Remove any legacy repository-level release secrets after confirming where the owner holds the keys; rotate if exposure is possible.

## Prepare (no upload)

1. Review the tested main commit and native PR checks under [repository protection](repository-protection.md). Confirm the Central Portal's `dev.praml` namespace, that the three 0.1.0 coordinates are available, and that Central can retrieve the public signing key. Verify the source commit and sign the release tag when authorized.
2. On that checkout, use installed Maven 3.9+/Java 25, trusted Maven settings, and the owner GPG agent. Supply the primary fingerprint of the authorized key; do not place a private key, passphrase or Central token in Maven arguments:

   ```sh
   python3 -B scripts/prepare-central.py /path/to/new-output-dir "$OWNER_GPG_FINGERPRINT"
   ```

   The official Maven GPG and Central Publishing plugins sign and create `central-bundle.zip` with upload disabled. The command validates release metadata, payload checksums, signatures and original consumer POM bytes. Only the Checkstyle JAR (with its sources and Javadoc) and the two parent POMs are included. CycloneDX writes `baseline-release.json` for those modules, not the test reactor or build-plugin dependencies.
3. Test the signed consumer artifacts, not an earlier install at the same coordinates. In a fresh shell without release credentials, create a fresh Maven repository from the checked ZIP. Only install the two fixture-only annotation processors, not the release modules:

   ```sh
   work=$(mktemp -d)
   unzip -q /path/to/new-output-dir/central-bundle.zip -d "$work/m2"
   export MAVEN_OPTS="-Dmaven.repo.local=$work/m2"
   mvn -B -ntp -f fixtures/processor/pom.xml install
   mvn -B -ntp -f fixtures/broken-processor/pom.xml install
   python3 -B scripts/verify-fixtures.py
   ```

4. Inspect the reports and keep the exact ZIP and SBOM. Record the reviewed main commit/signed tag, the checksums and relevant Actions run. That record is not a GitHub/SLSA attestation; resolve how to satisfy the existing provenance expectation where supported before a real release. There is no byte-identical rebuild or timestamp proof.

## Stage and publish (owner only, separately authorized)

- In the Central Portal, upload the exact checked ZIP as a **USER_MANAGED** deployment (no auto-publish). Inspect validation, signature and coordinate results. No live Central validation was attempted for #24.
- Only after explicit approval, publish that validated deployment without rebuilding, check the three coordinates resolve, and attach the CycloneDX JSON to the GitHub release for the approved signed tag. Don't treat a passing rehearsal as authorization.
- Adopt in pi-bridge only with separate approval after 0.1.0 is actually available. Reference image/support, hosted checks and repository protection remain release prerequisites under #24.
