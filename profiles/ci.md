# CI and release management (round 5)
1. Trunk-based development: main and short-lived feature branches.
2. Protect main: PRs and passing quality gates required.
3. Independent fresh-context AI review of the current PR head, then explicit owner review and squash merge. Baseline has one human owner; its native ruleset does not require a second reviewer.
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
16. Automate release preparation; require separate owner approvals for signing, USER_MANAGED staging and publication. The sole owner may approve their own GitHub release environment jobs; publication remains a separate human action.
17. Build once, verify and publish exact same artifacts. Release automation verifies the source commit and explicitly supplies its Git commit timestamp via `-Dproject.build.outputTimestamp=<epoch seconds>`. Reproducibility requires identical release inputs and timestamp, not a shared fixed date; ordinary local builds need no timestamp override. Do not rebuild at promotion/publication.
18. Test, coverage and analysis reports as CI artifacts and PR summaries.
19. Automatic test deployment, human approval for production.
20. Every substantial change linked to an issue.
Validate GitHub plan and SonarQube capabilities. Isolate untrusted PRs from privileged runners and release secrets. Use least privilege. Ensure squash commit titles preserve version semantics. No agent-authorized merge or release.

## Optimization
Fast: targeted local compile/tests; Verify: required PR gates; Deep: nightly and pre-release extended checks. Parallelize independent jobs selectively, cache dependencies and reuse compiled classes and reports. Measure actual wall time and runner cost. SonarQube is optional with explicit off/advisory/required modes; report advisory findings and outages explicitly, and fail closed when required. Never report skipped analysis as passed. Changed-code coverage follows profiles/testing.md, including trusted automated N/A evidence only for demonstrably non-executable changes. Required non-Sonar gates remain blocking. In Baseline, bind required checks to GitHub Actions and require a current base. A PR can still alter or spoof a check producer. Require explicit owner review of gate definitions, workflows, exceptions and actual evidence after independent fresh-context AI review; no mandatory external App/controller. Agents do not hold upstream write or owner/release credentials. Keep stricter consumer controls where applicable. #9 is a separate follow-up, not a release blocker.
