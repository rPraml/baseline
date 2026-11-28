# CI and release management (round 5)
1. Trunk-based development: main and short-lived feature branches.
2. Protect main: PRs and passing quality gates required.
3. Independent AI review and human approval.
4. Squash merge.
5. Conventional Commits.
6. Sign release tags; ordinary commits need not be signed.
7. Semantic Versioning.
8. Derive version from Conventional Commits, human confirmation.
9. Generate changelog automatically, e.g. git-cliff.
10. Versioned reusable GitHub workflows in Baseline.
11. Pin actions to full commit SHAs; automatic updates.
12. GitHub-hosted runners default; self-hosted as needed.
13. Linux default, additional OS according to product support.
14. Aim for PR gates under ten minutes; separate expensive checks.
15. Nightly full builds with extended checks.
16. Human release approval, then fully automated.
17. Build once, verify and publish exact same artifacts.
18. Test, coverage and analysis reports as CI artifacts and PR summaries.
19. Automatic test deployment, human approval for production.
20. Every substantial change linked to an issue.
Validate GitHub plan and SonarQube capabilities. Isolate untrusted PRs from privileged runners and release secrets. Use least privilege. Ensure squash commit titles preserve version semantics. No agent-authorized merge or release.
