# Testing

Use JUnit Jupiter, Surefire for unit tests and Failsafe for integration tests. Prefer real implementations and relevant negative cases; use real services (e.g. Testcontainers) where useful. Fix flakes rather than retrying to obtain a pass.

Use standard JaCoCo Maven checks for production code, with configurable defaults of 80% line and 70% branch in each code module. No changed-line or security-critical coverage gate. Avoid broad exclusions or unapproved threshold reductions. PIT is optional; use it when it adds value.
