# Web, containers and infrastructure (round 7)

**Implementation status:** profile adoption is deferred until after the Java/pi-bridge pilot; these rules are not Baseline 1.0 release prerequisites. This deferral is not a waiver of security requirements for any web/container implementation that is separately authorized.
1. Angular default; justified alternatives allowed.
2. TypeScript strict; justify any.
3. ESLint and Prettier mandatory.
4. npm, mandatory lockfile, npm ci.
5. Prefer Vitest.
6. Java coverage thresholds where applicable.
7. Playwright mandatory for essential user flows.
8. Aim for WCAG 2.2 AA; automated axe-core checks mandatory.
9. Lighthouse CI with project-specific performance budgets.
10. Prepare internationalization from the start; German and English default for UIs.
11. Generate REST clients from OpenAPI where useful.
12. Hadolint mandatory.
13. Trusted base images pinned by digest and automatically updated.

### Container security update policy (owner-approved)

- Prefer Renovate for daily automated dependency update proposals, including base image digests, Maven, npm, GitHub Actions and custom vendor versions/checksums.
- Install current packages from official APT repositories by default; do not pin individual APT package versions unless justified. Allow a narrowly scoped, documented Hadolint DL3008 exception for this policy.
- Rebuild container candidates daily without build cache, refreshing package indexes and applying available security updates (including inherited packages). Scan existing published image digests daily against refreshed vulnerability data; notify on actionable findings or failed checks.
- Require Trivy, SBOM, applicable license checks and functional tests before promotion; preserve existing security thresholds, exception rules and human release approval. Publish immutable versioned images and record installed package versions in the SBOM. Consumers pin digests and receive automated update proposals.
- Mutable APT repositories mean independent Docker rebuilds need not be byte-identical. Build once and promote the same verified image digest; reproducible Java builds remain required.
14. Non-root, minimal privileges, read-only filesystem where possible.
15. AMD64 and ARM64 for publicly distributed server applications.
16. GHCR default container registry.
17. Docker Compose for external services and reproducible local setup.
18. ShellCheck and shfmt mandatory for shell scripts.
19. actionlint and zizmor mandatory for GitHub workflows.
20. markdownlint and automated link checks.
21. EditorConfig and .gitattributes mandatory.
22. Versioned infrastructure configuration; no secrets in repository.
23. Parameterized SQL, migrations and integration tests with real databases.
24. Documented and tested recovery for persistent production applications.
25. Add language-specific profiles as needed; general standards always apply.
