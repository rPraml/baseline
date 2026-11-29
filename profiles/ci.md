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
17. Build once, verify and publish exact same artifacts. Release automation verifies the source commit and explicitly supplies its Git commit timestamp via `-Dproject.build.outputTimestamp=<epoch seconds>`. Reproducibility requires identical release inputs and timestamp, not a shared fixed date; ordinary local builds need no timestamp override. Do not rebuild at promotion/publication.
18. Test, coverage and analysis reports as CI artifacts and PR summaries.
19. Automatic test deployment, human approval for production.
20. Every substantial change linked to an issue.
Validate GitHub plan and SonarQube capabilities. Isolate untrusted PRs from privileged runners and release secrets. Use least privilege. Ensure squash commit titles preserve version semantics. No agent-authorized merge or release.

## Optimization
Fast: targeted local compile/tests; Verify: required PR gates; Deep: nightly and pre-release extended checks. Parallelize independent jobs selectively, cache dependencies and reuse compiled classes and reports. Measure actual wall time and runner cost. SonarQube: persistent self-hosted Community Build initially; off locally and advisory initially in CI. Validate outages and failing gates before making it required by owner decision. In advisory mode report findings and outages explicitly; required mode fails closed. Never report skipped analysis as passed. Community main-branch analysis after merge and nightly; validate PR analysis and changed-code coverage separately. Required non-Sonar gates remain blocking. Protect gate definitions, workflows and exceptions with special human approval and trusted enforcement outside the PR's control. Issue #9 is separate and has no waiver.
