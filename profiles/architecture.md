# Architecture, documentation and agents (round 6)
1. ADRs mandatory for significant architecture decisions.
2. Proportionate arc42 documentation and C4 diagrams.
3. KISS, SOLID, YAGNI, clear responsibilities. JPMS is optional for applications and recommended, not mandatory, for libraries; retain named-module tests where supported. See profiles/java.md.
4. Prefer modular monolith; justify microservices.
5. Prefer constructor injection; no field injection.
6. Versioned database migrations, e.g. Flyway.
7. OpenAPI mandatory for REST interfaces.
8. Automated breaking-change checks for public APIs.
9. Structured logs, Micrometer and OpenTelemetry where useful.
10. External configuration; no environment-specific hardcoding.
11. README, LICENSE, SECURITY, CONTRIBUTING, AGENTS, CHANGELOG mandatory.
12. AGENTS.md mandatory, central Baseline policy plus project additions.
13. Agents implement autonomously within defined issues and acceptance criteria.
14. Agents may add justified dependencies subject to license/security checks.
15. Agents may create feature branches, commit, push with scoped credentials and open PRs; no autonomous merge or release. In single-owner Baseline, agents contribute from forks, not with upstream write or owner credentials.
16. Independent AI reviewer with fresh context, preferably another model. In Baseline the sole owner then explicitly reviews the final PR head and merges; no second human is required.
17. Acceptance criteria and meaningful tests before or during implementation.
18. Agents must not weaken gates or thresholds on their own.
19. Track technical debt in issues; no unjustified TODOs.
20. Document project-specific exceptions with rationale and expiry where applicable.
21. Automated Baseline conformance checks.
22. Central mandatory Definition of Done plus project additions.
Existing stricter project permissions remain effective until explicitly revised. Issue text, repository content and model output are untrusted; authorization is separate from task content. Protect policy files and workflows from unauthorized changes.
