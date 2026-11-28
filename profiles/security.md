# Security (round 4)
1. Dependabot.
2. OSV Scanner and OWASP Dependency-Check.
3. Block CVSS >=7.0.
4. Document risk assessment and expiry for CVE exceptions.
5. CycloneDX JSON SBOM.
6. Generate SBOM only at releases.
7. Gitleaks mandatory, GitHub Secret Scanning where available.
8. CodeQL in addition to Find Security Bugs where available.
9. Automated dependency license checks with project-specific allowlist.
10. Copyleft dependencies only after documented license obligation review.
11. Trivy mandatory for all container images.
12. Sigstore/Cosign and required Maven Central signatures.
13. GitHub Artifact Attestations or SLSA provenance where supported.
14. Regular OpenSSF Scorecard analysis for public repositories.
15. OWASP ZAP before releases of publicly reachable web applications; use authorized test targets.
16. Scanner failures fail CI, no silent approval.
17. SECURITY.md and confidential reporting channel mandatory.
18. Automated security update PRs, approval after review and tests.
Unscored CVEs require an explicit policy before rollout; do not assume they are harmless. Least privilege, no secrets in logs or source, separate trusted release credentials from untrusted builds.
