# Web, containers and infrastructure (round 7)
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
