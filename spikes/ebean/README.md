# Ebean compatibility spike

Standalone experimental POM, independent of Baseline parents. Not production configuration. See [REPORT.md](REPORT.md) for results, recommendation, exact versions and outstanding Phase 1 gaps.

With JDK 25, Maven 4 and Docker, from this directory:

```sh
mvn -B -ntp clean verify
```

This runs SQLite JVM unit tests and real PostgreSQL Testcontainers integration tests, including Spring Boot 4 / Ebean transaction boundaries and a deliberately unenlisted negative control. Tests require Docker and use disposable databases. Migration and native executable tests are **separate**: see [migrations/README.md](migrations/README.md) and [native/README.md](native/README.md). No single command above runs all three projects.

No Baseline formatter, coverage, mutation, security, license or other gate is claimed passing. Phase 1 remains incomplete; no adoption, merge or publication is implied.
