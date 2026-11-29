# Standalone Ebean migration spike

Experimental JVM-only fixture, independent of the neighboring Ebean fixture. It is not production migration advice. Ebean 17.2.0's `DbMigration` generates model diffs offline for PostgreSQL and SQLite; Ebean Migration 14.3.0 explicitly applies the resulting versioned SQL. No automatic application-start DDL is enabled. `CustomerV1` and `CustomerV2` deliberately represent successive snapshots of the same table; only one is registered with the offline generator at a time. V2 adds nullable `email`. SQL and Ebean model XML under `src/main/resources/dbmigration` are generated artifacts intended for review, not hand-written schema.

## Reproduce generation

From this directory, with JDK 25 and Maven (tested with 3.9.9), generate in a new empty resource directory, then compare with checked-in scripts:

```sh
mkdir -p target/generated-check
# Use an empty directory: existing model history determines the next diff.
rm -rf target/generated-check/dbmigration
for v in 1 2 2; do
  mvn -B -ntp process-classes exec:java \
    -Dexec.mainClass=dev.praml.spike.migrations.Generate \
    -Dexec.args="$v target/generated-check" -Dexec.cleanupDaemonThreads=false
done
diff -ru src/main/resources/dbmigration target/generated-check/dbmigration
```

The third invocation reports no changes. The optional second argument is an existing resources directory; without it Ebean writes to `src/main/resources`. Do not regenerate over an existing migration history expecting it to reconstruct V1. The enhancer runs at `process-classes`, not `compile`. The explicit offline server configuration is important: supplying only `setServerConfig` caused Ebean to use its default server and discover both snapshots in this setup. The exec daemon cleanup option avoids waiting on Ebean's background thread in the Maven process.

## Test both databases

Tests require a disposable PostgreSQL database; they fail rather than silently skip when the URL is absent. The role must be able to create/drop schemas. The example uses a local, randomly bound port and disposable credentials, and stops only the container it creates:

```sh
id=$(docker run -d --rm -e POSTGRES_USER=spike -e POSTGRES_PASSWORD=spike \
  -e POSTGRES_DB=spike -p 127.0.0.1::5432 postgres:16-alpine)
trap 'docker stop "$id" >/dev/null' EXIT
until docker exec "$id" pg_isready -U spike >/dev/null 2>&1; do sleep 1; done
port=$(docker port "$id" 5432/tcp | awk -F: '{print $NF}')
export MIGRATION_PG_URL="jdbc:postgresql://127.0.0.1:$port/spike"
export MIGRATION_PG_USER=spike MIGRATION_PG_PASSWORD=spike
mvn -B -ntp clean test
```

SQLite uses a temporary file. Each database tests V1 installation, a persisted row, V2 upgrade and row preservation, re-running migrations, checksum rejection of modified V1 SQL, a NOT NULL negative control, and a fresh installation of both versions. The latter resets the two fixture tables in the isolated database/schema. The tests stage only V1 then both scripts using temporary classpath resources; they do not fake migration application. Ebean's runner closes the connection it receives and changes auto-commit, so the fixture uses a close-shielded borrowed connection and restores auto-commit. Never point these tests at a production database.

## Evidence and limitations

On Linux, Temurin 25.0.5.1, Maven 3.9.9, PostgreSQL `postgres:16-alpine` image digest `sha256:f2f98726820d0342055351c6e9d36e705f5bfffb3dd53ff556325114b08afb6d`, PostgreSQL JDBC 42.7.7 and SQLite JDBC 3.49.1.0, `clean test` passed 2 tests, 0 failures/errors/skips (5.119 s Maven, 7.246 s wall; warm cache). Offline regeneration produced identical files and a subsequent no-change result. The initial runner test failed twice while discovering connection ownership and auto-commit behavior; both were repaired. Earlier generator attempts showed enhancement must run and an explicitly constructed offline server must be supplied. An exploratory Java 21 override also passed but is not the policy-target evidence. Warnings include Maven's deprecated Unsafe use on JDK 25 and SQLite JDBC native-access restrictions.

Only an additive nullable column and small synthetic data set were exercised. No destructive/schema-rebuild migrations, concurrent startup, rollback recovery, multi-node locking, Spring transactions, Maven 4, production pool, migration compatibility across upgrades, native-image build, performance, or deployment are validated. SQLite JDBC uses a native library even though this is a JVM test. Formatter, coverage, mutation, static analysis, security/license and other Baseline gates are not configured or claimed passing; CI, dependency review, independent review and human approval remain open. AI cost not measured. See [Ebean migration documentation](https://ebean.io/docs/db-migrations) and [migration details](https://ebean.io/docs/db-migrations/detail). Versions are spike inputs, not approved recommendations.
