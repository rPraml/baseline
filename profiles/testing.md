# Testing (round 3)
1. JUnit Jupiter mandatory.
2. Prefer AssertJ.
3. Mockito allowed; prefer real implementations.
4. JaCoCo line coverage >=80%.
5. Branch coverage >=80%.
6. Changed-code coverage >=90% on PRs. Trusted automated evidence may establish N/A only for demonstrably non-executable changes; no per-case human approval is required. Missing/stale evidence, ambiguous mapping or missing executable coverage blocks. Changed-code coverage does not apply to main/nightly builds that verify a single commit without a comparison; all other coverage gates still apply.
7. Security-critical line coverage >=95%.
8. Coverage shortfall fails build.
9. PIT on scheduled CI and before releases; classpath execution is permitted.
10. Mutation score >=75%.
11. Prefer Testcontainers with real services for integration tests.
12. jqwik optional.
13. Jazzer optional.
14. JMH mandatory for performance-critical components.
15. Use JCStress and Awaitility selectively for relevant concurrency concerns.
16. Fix flaky tests; no automatic retries to obtain a pass.
17. Synthetic or demonstrably anonymized test data only.
18. Surefire unit tests, Failsafe integration tests.
19. For projects claiming native support, test the actual executable runtime and negative cases before release; classpath AOT/native pipelines are permitted.
Define measurement scope, security-critical classification and changed-code measurement before enforcement. Retain >=80% line/branch, >=90% changed-code and >=95% security-critical coverage, plus >=75% mutation score with meaningful business tests. Do not game coverage, delete tests or broadly exclude code. #12 required Actions checks, independent AI review and explicit owner verification of actual gate evidence remain required for Baseline. A green check alone does not prove that a PR left its producer or policy intact.
