# Baseline standards

Baseline accelerates product development. Prefer standard Maven plugins and GitHub Actions over custom infrastructure. This document and the profiles supersede conflicting historical reports and unreleased configurations.

- Java 25 LTS and installed Maven 3.9+ (no wrapper). Keep strict compilation, focused style and architecture checks, and standard JaCoCo checks. See [Java](profiles/java.md) and [testing](profiles/testing.md).
- Canonical IntelliJ formatting is mandatory in CI using the isolated official Qodana Community image. Product security and license checks remain blocking; the formatter image's CVE findings are informational, not a product or release gate. See [security](profiles/security.md).
- Use protected main, normal PR checks, independent fresh-context AI review and explicit owner review, squash merge and publication. Agents may contribute on scoped branches or forks, never using owner/release credentials or bypassing protections. See [CI](profiles/ci.md).
- Publish through official Central and Maven GPG tooling after offline verification and explicit approval. No byte-identical build proof or Git timestamp requirement. Keep required Central metadata and signatures, and a release CycloneDX SBOM.
- Use lightweight [architecture documentation](profiles/architecture.md). Record gaps, owner-approved exceptions, and actual results. Do not silently skip security checks or present advisory/skipped analysis as passing.

[Roadmap](ROADMAP.md) and [Definition of Done](DEFINITION_OF_DONE.md) guide adoption. Existing stricter consumer policies remain in effect until their owners revise them.
