# Ebean SQLite JVM spike

Preliminary, incomplete phase 1 experiment, not a Baseline parent or production configuration. See [REPORT.md](REPORT.md) for evidence, recommendation and blockers. Requires JDK 25 and Maven with access to Maven Central. From this directory run:

```sh
mvn -B clean test
```

The compiler annotation processor generates `QCustomer`; the Ebean Maven plugin enhances the entity and query bean during the build. Tests use a fresh temporary SQLite file and hand-written schema per test. They cover insert/read/update/delete, generated typed-query matches and misses, explicit transaction commit and rollback, and a NOT NULL constraint failure. No external service or credentials are needed. SQLite JDBC loads its bundled native library; this is a JVM test, not a GraalVM native-image build.

Tested with Ebean/plugin/generator 17.2.0, SQLite JDBC 3.49.1.0, JUnit 5.12.2, Maven 3.9.9 and Temurin 25.0.5.1 on Linux. A warm `clean test` took 2.735 seconds (3 tests, no failures). Java 25 emits a restricted native-access warning from SQLite JDBC, and Ebean warns that the SQLite datasource defaults to auto-commit; explicit commit and rollback were verified for this fixture only. An initial dependency-resolution failure due to an incorrect querybean artifact was repaired; the querybean runtime is provided transitively by Ebean SQLite.

The same tests also passed with Maven 4.0.0-rc-7 and Azul Zulu 25.0.5.1, using a separate cold Maven repository; see the report for the command and timings. This experiment does not validate native-image, other databases, concurrency, migrations, production pooling, performance, or deployment. Formatter, lint, coverage, mutation, security, license and other Baseline gates are not configured or claimed as passing. Dependency security and license reviews, CI evidence, and independent/human review remain outstanding. Versions are experimental, not approved recommendations.
