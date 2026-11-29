# Spring Boot 4 / Ebean native runtime spike

Standalone experimental fixture, not production configuration or a general compatibility claim. It uses Spring Boot 4.0.2, Ebean 17.2.0 with Maven enhancement and query-bean generation, `SpringJdbcTransactionManager`, Spring JDBC/Hikari, PostgreSQL JDBC 42.7.9 and SQLite JDBC 3.49.1.0. The CRUD fixture exercises an enhanced entity, typed queries, Spring transaction commit and rollback for Ebean and JDBC writes, and JDBC verification of updates and deletes. Failures throw rather than relying on Java assertions.

**Destructive:** CRUD mode (without `--fixture-migrate`) drops and recreates `customer` and `audit_entry`. Use only disposable databases, never shared or production databases. Do not run CRUD against a migrated database. Migration mode explicitly runs Ebean's migration runner and exits without CRUD; no migration runs automatically.

## Results

On Linux with GraalVM CE 25.6.5.1+2.1, the current native image built successfully with `JAVA_TOOL_OPTIONS=-Djava.io.tmpdir=/var/tmp/baseline-issue14-native` and the POM's `-H:TempDirectory=${java.io.tmpdir}`. The fifth build took 5m14s wall time, with peak RSS 2.39 GiB. The POM also limits the build heap to 2 GiB and parallelism to 2.

Build attempts:

1. The first attempt failed during image creation while writing under `/tmp/SVM-*`, with `/tmp` nearly full.
2. A bounded retry also failed there; setting `TMPDIR` alone did not move native-image scratch files. Both failures were consistent with tmp space exhaustion, though not conclusive proof of cause.
3. Setting `JAVA_TOOL_OPTIONS` alone still failed.
4. With `JAVA_TOOL_OPTIONS` and the POM's `-H:TempDirectory`, the build succeeded on prior code.
5. The build succeeded on current code with the same scratch configuration; timing and RSS are above.

`./test-native.sh` passed in 10.2s against SQLite and disposable PostgreSQL (Docker `postgres:16-alpine`): fresh migration, V1-to-V2 upgrade preserving a row, repeat migration, CRUD and negative control on each backend. The upgrade starts with a V1-only migration using the packaged JVM application, then uses the native executable for V2. The negative control is an **intentional startup failure**, not a transaction rollback test; the script checks its message and unchanged database counts. The positive CRUD fixture separately exercises rollback.

Earlier JVM checks also covered SQLite and PostgreSQL, including a modified SQLite V1 resource that failed its checksum check while preserving the row. Ebean warned about the datasource defaulting to auto-commit, and SQLite emitted a restricted native-access warning. Logs under `/tmp` are ephemeral.

**Provenance caveat:** `test-native.sh` tests an existing executable and packaged JAR; it does not build them or prove they correspond to each other or to current sources. Stale artifacts can give misleading results. Clean and rebuild both as below before attributing results to a checkout.

## Migrations and limitations

The POM copies generated SQL from `../migrations/src/main/resources/dbmigration`; native resource metadata includes SQL and Ebean runner resources. Ebean index files enable classpath discovery without filesystem directory scanning. Each line is `signed CRC32,filename`, with CRC32 over UTF-8 lines without line terminators. When adding or regenerating SQL, update both indexes and review the scripts. The fixture validates listed resources and checksums, but **index completeness requires manual review**: omitted migrations are not detected automatically. An indexed resource change without an index change fails closed; Ebean also checks applied history.

Concurrent migration, recovery and non-additive upgrades are not established. These limited fixture results do not establish production readiness. Formatter, static analysis, coverage, architecture, security, license, CI and independent review gates remain outstanding; no production adoption is recommended.

## Reproduce

From this directory, use Java 25 GraalVM with `native-image`, Maven, sufficient disk-backed scratch space and memory, Docker access (including the `postgres:16-alpine` image), `sqlite3`, `unzip` and Bash. The script creates and removes a disposable PostgreSQL container and temporary SQLite databases under `/var/tmp`; it needs access to a local Docker daemon and a free loopback port. Coordinate machine resources and check for other native-image processes before building. Never supply production credentials or databases.

```sh
export JAVA_HOME=/path/to/graalvm-ce-25
export PATH="$JAVA_HOME/bin:$PATH"
mkdir -p /var/tmp/baseline-issue14-native
export JAVA_TOOL_OPTIONS=-Djava.io.tmpdir=/var/tmp/baseline-issue14-native
mvn -B -ntp clean package
mvn -B -ntp -Pnative native:compile
./test-native.sh
```

The clean package step produces the JAR needed for the V1 upgrade setup; native compile produces the executable. The script requires both and does not rebuild them. It removes its temporary data on exit. For manual migration runs, configure a disposable datasource and invoke the packaged JAR or native executable with `--fixture-migrate`; review migration scripts first.
