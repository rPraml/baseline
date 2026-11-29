# Owner runbook: Central 0.1.0 (#11)

The release contains `dev.praml:baseline-checkstyle` (JAR, sources and Javadoc), `dev.praml:baseline-parent`,
and `dev.praml:baseline-spring-boot-parent` (both POMs). The reactor and fixtures are not shipped.

## Owner setup

1. Confirm [repository protection](repository-protection.md), the reviewed `main` commit and its passing PR checks,
   including native runtime. Verify access to the `dev.praml` namespace in [Central Portal](https://central.sonatype.com/),
   that the release coordinates are not already staged or published, and that Central can retrieve the public signing key.
2. In GitHub **Settings → Environments**, create `release` before dispatching the workflow. Allow deployments only from
   the `main` branch (no tags), require the owner as reviewer, disable prevent self-review so the sole owner can approve
   their own dispatch, and disallow administrator bypass.
3. Store these four secrets in the `release` environment, keeping their existing names:

   | Secret | Value |
   | --- | --- |
   | `GPG_PRIVATE_KEY` | ASCII-armored export of one release signing key |
   | `GPG_PASSPHRASE` | Its passphrase |
   | `CENTRAL_USERNAME` | Central Portal user token username |
   | `CENTRAL_PASSWORD` | Central Portal user token password |

   Re-enter the values from the owner's trusted source; GitHub does not return stored secret values. Verify the
   environment entries and remove any repository-level or legacy environment copies. Rotate if exposure is possible.
   Never give owner or release credentials to agents. A Portal token may also allow publication; the workflow limits
   the upload mode, not the token's permissions.

## Stage and publish

1. When authorized to stage, dispatch **Baseline Central release** in GitHub Actions on `main`. Verify the run's commit
   is the one reviewed, then approve the `release` environment. Do not dispatch or approve merely to test the workflow:
   every successful release run uploads to Central.
2. The job uses installed Maven 3.9+ and Java 25. It reuses `scripts/prepare-central.py` from the uncredentialed PR
   rehearsal: the official Maven GPG and Central Publishing plugins sign and bundle the three modules with Maven
   upload and auto-publication disabled. The script checks POMs, metadata, checksums and signatures and produces a
   CycloneDX SBOM. The workflow tests consumers against the signed bundle in a fresh local Maven repository before
   uploading that same ZIP through the [Central Publisher API](https://central.sonatype.org/publish/publish-portal-api/)
   as `USER_MANAGED`. This workflow requires no reproducibility checks or attestations. It does not rebuild,
   publish, create tags or create a GitHub release.
3. Record the commit, run URL and deployment ID from the job summary. Retain the ZIP and SBOM from the `central-release`
   Actions artifact. If the upload fails or times out, check the Portal for an existing deployment before retrying.
   Upload success only means Central accepted the ZIP, not that it validated the release.
4. In Central Portal, verify the deployment ID, coordinates and `VALIDATED` status. When separately authorized to
   publish, publish that same deployment in the Portal. Verify the coordinates resolve publicly. Retain the CycloneDX
   JSON with the GitHub release for the approved signed tag. No consumer adoption is implied.

For a no-upload test, use the PR job **Central bundle rehearsal (ephemeral key)**. It runs the same Maven preparation
with a disposable key and no Portal token. Do not use the release workflow for rehearsal.
