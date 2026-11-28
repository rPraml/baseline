# Baseline — Engineering standards — draft 0.1
Policy proposal, not yet a released or validated configuration. Apply by technology and risk; document exceptions with owner, reason and expiry.
Mandatory baseline: reproducible pinned build inputs, wrapper where applicable, automated tests, formatting and linting, secret scanning, dependency vulnerability scanning, dependency update automation, license review, SBOM for distributable software, least-privilege CI, pinned action SHAs, protected main and required checks where supported. No secrets in logs or repository. Review and human release approval. Prefer local checks independent of hosted services.
Java default: Maven, Java 25 for new backend projects; Gradle for Android or justified exceptions. See profiles/java.md.
Repository baseline: README, LICENSE, SECURITY, CONTRIBUTING, AGENTS, editorconfig, gitattributes, CI, dependency updates, issue/PR templates, ADRs, changelog; NOTICE and code of conduct where applicable.
CI: fast local verify; PR integration/security/coverage; scheduled mutation/fuzz/deep scans as applicable; release SBOM, checksums, provenance and signing. No automatic release from agent output.
Vulnerability policy: block unreviewed high/critical findings; assess exploitability and lower severity findings; scoped expiring exceptions. Scanner failures must not silently pass.
Version standards and pin consumers. Public projects must not require private credentials to build. No project secrets in this public repository.
