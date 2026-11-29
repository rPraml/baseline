# Testing (round 3)
1. JUnit Jupiter mandatory.
2. Prefer AssertJ.
3. Mockito allowed; prefer real implementations.
4. JaCoCo line coverage >=80%.
5. Branch coverage >=80%.
6. Changed-code coverage >=90% on PRs; a PR result of N/A requires explicit justification and trusted human approval under #12. Missing executable coverage is not N/A. Changed-code coverage does not apply to main/nightly builds that verify a single commit without a comparison; all other coverage gates still apply.
7. Security-critical line coverage >=95%.
8. Coverage shortfall fails build.
9. PIT mandatory on scheduled CI and before releases.
10. Mutation score >=75%.
11. Prefer Testcontainers with real services for integration tests.
12. jqwik optional.
13. Jazzer optional.
14. JMH mandatory for performance-critical components.
15. Use JCStress and Awaitility selectively for relevant concurrency concerns.
16. Fix flaky tests; no automatic retries to obtain a pass.
17. Synthetic or demonstrably anonymized test data only.
18. Surefire unit tests, Failsafe integration tests.
19. Native Image runtime tests mandatory before releases for native projects.
Define measurement scope, security-critical classification and changed-code measurement before enforcement. Do not game coverage, delete tests or broadly exclude code. Issue #12 tracks protected enforcement; a PR must not approve its own N/A determination.
