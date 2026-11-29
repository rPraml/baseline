# Security (round 4)
1. Renovate preferred for daily automated dependency update proposals (supersedes the original Dependabot choice). Follow the container update policy in profiles/web.md; existing security gates and human approvals remain mandatory.
2. OSV Scanner checks CycloneDX SBOM; OWASP Dependency-Check removed.
3. Use the highest attributable CVSS base score across versions 3.1 and 4: 0–3.9 is informational, 4.0–6.9 is a warning, and >=7.0 blocks. Unscored findings block pending a documented manual assessment. Scanner errors block; they are not approvals.
4. Document risk assessment and expiry for CVE exceptions.
5. CycloneDX JSON SBOM.
6. Generate temporary SBOMs for PR checks; publish SBOMs at releases. Plan later central Dependency-Track deployment for continuous released-version monitoring.
7. Gitleaks mandatory, GitHub Secret Scanning where available.
8. CodeQL where available.
9. Automatically check all resolved production and test dependency licenses, including transitive dependencies. Globally allow Apache-2.0, MIT, EPL-1.0 and EPL-2.0; retain previously approved BSD-2-Clause, BSD-3-Clause and any existing permissive approvals. No component-specific approval is required for globally allowed licenses. Applicable license and notice obligations remain mandatory.
10. For a genuine SPDX `OR`, one approved alternative suffices; for `AND`, every applicable license must be approved. Do not infer `OR` from a flat metadata list. GPL, LGPL and AGPL require explicit review if selected or required; unknown or ambiguous license terms require explicit review.
11. Trivy is mandatory for product images. The isolated Qodana development tool is covered by the exception below.
12. Sigstore/Cosign and required Maven Central signatures.
13. GitHub Artifact Attestations or SLSA provenance where supported; not required for Baseline's own manual Central release.
14. Regular OpenSSF Scorecard analysis for public repositories.
15. OWASP ZAP before releases of publicly reachable web applications; use authorized test targets.
16. Scanner failures fail CI, no silent approval.
17. SECURITY.md and confidential reporting channel mandatory.
18. Automated security update PRs, approval after review and tests.
Least privilege, no secrets in logs or source, isolate release credentials in owner-approved, `main`-only environments (not repository secrets). For Baseline, the sole owner approves each protected release environment; agents cannot access owner/release credentials or publish. The mandatory digest-pinned official Qodana Community formatter is isolated development tooling, not a shipped artifact. Its image CVE findings are informational, not release blockers; this does not claim zero risk or redistribution rights. Existing product vulnerability, secret and license policies remain blocking until the owner approves exact replacements.

Validate SBOM completeness, resolved transitive dependencies, OSV coverage and CVSS enforcement; scanner errors fail required checks.
