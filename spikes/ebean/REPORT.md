# Ebean compatibility experiment — preliminary, blocked

## Decision

Do not adopt yet. Continue evaluating Ebean as an **optional**, PostgreSQL-first ORM, given the owner's experience; defer any SQLite commitment and all native-image claims until the missing runtime experiments pass. This is not an architecture approval, security clearance, or a completed Phase 1. A JDBC-oriented alternative such as Spring JDBC is worth comparing if transaction integration or native runtime proves problematic; no comparative benchmark has been run. No production DDL, parent changes or publishing are proposed.

## Reproducible evidence

See README for the fixture and commands. The model is a single customer entity, schema created by handwritten SQL, local SQLite file, and Ebean-managed explicit transactions. It is **not** a Spring transaction test or migration test. Assertions cover create/read/update/delete, typed query hit/miss, explicit commit/rollback and a database NOT NULL violation. The update confirms persisted state, but does not inspect generated update SQL or establish dirty-column tracking semantics. No relationships are modeled. Direct JDBC is used only for schema creation, not transactional integration.

| Component | Version | Evidence |
| --- | --- | --- |
| JDK | Azul Zulu 25.0.5.1 | Maven 4 run below |
| Maven | 4.0.0-rc-7 | SQLite JVM fixture only |
| Ebean, Maven enhancement plugin, querybean generator | 17.2.0 | compilation, enhancement and runtime on fixture |
| SQLite JDBC | 3.49.1.0 | SQLite JVM fixture only |
| JUnit Jupiter | 5.12.2 | three tests |
| Spring Boot 4, PostgreSQL/Testcontainers, Ebean Migration, GraalVM CE 25 | not pinned or tested | compatibility unknown |

On Linux with a separate Maven local repository, the following cold-cache command passed 3 tests, 0 failures/errors/skips, in 15.3 s wall clock (Maven reported 11.829 s):

```sh
export JAVA_HOME=/path/to/zulu25.38.201-ca-jdk25.0.5.1-linux_x64
/path/to/apache-maven-4.0.0-rc-7/bin/mvn -B -ntp \
  -Dmaven.repo.local=/tmp/baseline-issue14-m2 clean test
```

Run from `spikes/ebean/`; use an empty, private local repository to reproduce a cold resolution. The SQLite JDBC driver emitted a Java restricted-native-access warning and Ebean warned that the data source defaults to auto-commit. Explicit Ebean rollback passed but this does not resolve whether a production pool or Spring participates correctly. The implementation agent also ran Maven 3.9.9 with Temurin 25.0.5.1, warm 2.735 s, three tests passing. One initial querybean dependency resolution error was repaired. The first attempt at timing the Maven 4 run failed because `/usr/bin/time` was absent; shell `time` was used instead.

## Open experimental work

- Pin and actually test Spring Boot 4, PostgreSQL and Testcontainers, GraalVM CE 25 and Ebean Migration together. Verify injected Spring DataSource and both Ebean and JDBC work within the same Spring commit and exception-triggered rollback; add negative controls.
- Use one entity model against real PostgreSQL and SQLite. Exercise relationships, dirty-column tracking, direct SQL and dialect differences, plus a missing-enhancement negative fixture.
- Generate and review versioned migration SQL for both dialects. Independently test fresh installation and upgrade preserving data. Distinguish offline generation from explicit runtime application; do not enable automatic production DDL.
- Compile and **run** native executables through CRUD, typed query, rollback and migration for both dialects. Inspect reflection, service/resource inclusion and JDBC native library requirements. The generated JVM classes include entity-register service and reflection metadata, but that alone is not a working native executable. No native build was attempted; coordinate memory-intensive builds with PR #13.
- Review direct and transitive licenses, SBOM and vulnerabilities; no scanner or license clearance has been performed. No claim that dependencies are safe or acceptable is made.
- After PR #13 merges, separately verify parent inheritance, enhancer ordering with JaCoCo/PIT, Error Prone/NullAway and generated code/annotation processors. Baseline formatter, coverage, security and other gates were not run or passed. CI, independent review and human approval remain open. No exception to policy is requested or implied.

## Upstream context, not compatibility proof

Ebean's [enhancement documentation](https://ebean.io/docs/setup/enhancement) describes instrumentation, and its [troubleshooting guide](https://ebean.io/docs/trouble-shooting) warns about missing enhancement for query beans. Ebean documents [database migrations](https://ebean.io/docs/db-migrations) and both [PostgreSQL](https://ebean.io/docs/database/postgres) and [SQLite](https://ebean.io/docs/database/sqlite) platforms. GraalVM's [tested library list](https://www.graalvm.org/native-image/libraries-and-frameworks) lists `io.ebean:ebean-migration` from 13.10.0; this does not establish compatibility of this stack or native runtime behavior. These sources motivate tests, not adoption. No migration version has been selected on their basis.
