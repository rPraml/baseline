#!/usr/bin/env bash
# Exercise an existing image only. Requires Docker, sqlite3, unzip and Java 25.
set -euo pipefail
cd "$(dirname "$0")"
base=$PWD
native="$base/target/ebean-native-fixture"
jar="$base/target/ebean-native-fixture-1.0-SNAPSHOT.jar"
java_bin="${JAVA_HOME:+$JAVA_HOME/bin/}java"
for cmd in docker sqlite3 unzip "$java_bin"; do command -v "$cmd" >/dev/null || { echo "Missing: $cmd" >&2; exit 1; }; done
[[ -x $native && -f $jar ]] || { echo 'Existing native executable and packaged JVM jar required; no build is performed.' >&2; exit 1; }
work=$(mktemp -d /var/tmp/ebean-native-test.XXXXXXXX)
container=
cleanup() {
    if [[ -n $container ]]; then docker rm -f "$container" >/dev/null 2>&1 || true; fi
    rm -rf "$work"
}
trap cleanup EXIT
export TMPDIR="$work"
# Extract the packaged application, never modifying target/classes or the image.
unzip -q "$jar" 'BOOT-INF/classes/*' 'BOOT-INF/lib/*' -d "$work/jvm"
classes="$work/jvm/BOOT-INF/classes"
for platform in postgres sqlite; do
    index="$classes/dbmigration/$platform/idx_$platform.migrations"
    [[ $(wc -l < "$index") -eq 2 ]] && grep -q ',1.0__initial.sql$' "$index" && grep -q ',2.0__add_email.sql$' "$index" || {
        echo "Unexpected migration index: $index" >&2; exit 1;
    }
    grep ',1.0__initial.sql$' "$index" > "$index.v1"
    mv "$index.v1" "$index"
    rm "$classes/dbmigration/$platform/2.0__add_email.sql"
done
container=$(docker run -d --rm -e POSTGRES_PASSWORD=fixture -e POSTGRES_USER=fixture -e POSTGRES_DB=postgres -p 127.0.0.1::5432 postgres:16-alpine@sha256:f2f98726820d0342055351c6e9d36e705f5bfffb3dd53ff556325114b08afb6d)
for ((i=0; i<60; i++)); do
    if docker exec "$container" pg_isready -U fixture -d postgres >/dev/null 2>&1; then break; fi
    if (( i == 59 )); then echo 'PostgreSQL did not become ready' >&2; exit 1; fi
    sleep 1
done
port=$(docker port "$container" 5432/tcp | awk -F: 'NR==1 {print $NF}')
for db in fresh upgrade crud; do docker exec "$container" createdb -U fixture "$db"; done

select_db() {
    backend=$1 db=$2
    if [[ $backend == sqlite ]]; then
        export SPRING_DATASOURCE_URL="jdbc:sqlite:$work/$db.sqlite" SPRING_DATASOURCE_DRIVER_CLASS_NAME=org.sqlite.JDBC
        unset SPRING_DATASOURCE_USERNAME SPRING_DATASOURCE_PASSWORD
    else
        export SPRING_DATASOURCE_URL="jdbc:postgresql://127.0.0.1:$port/$db" SPRING_DATASOURCE_DRIVER_CLASS_NAME=org.postgresql.Driver
        export SPRING_DATASOURCE_USERNAME=fixture SPRING_DATASOURCE_PASSWORD=fixture
    fi
}
sql() {
    if [[ $backend == sqlite ]]; then sqlite3 -batch -bail "$work/$db.sqlite" "$1"
    else docker exec "$container" psql -X -v ON_ERROR_STOP=1 -U fixture -d "$db" -Atq -c "$1"; fi
}
expect_sql() {
    local actual
    actual=$(sql "$1")
    [[ $actual == "$2" ]] || { echo "SQL assertion failed ($backend/$db): $1; expected [$2], got [$actual]" >&2; exit 1; }
}
run_native() {
    local label=$1; shift
    if ! "$native" "$@" >"$work/native.log" 2>&1; then
        echo "Native $label failed ($backend/$db):" >&2; tail -80 "$work/native.log" >&2; exit 1
    fi
    grep -q "$label PASS" "$work/native.log" || { echo "Missing $label PASS ($backend/$db)" >&2; exit 1; }
}
for backend_name in sqlite postgres; do
    select_db "$backend_name" fresh
    run_native MIGRATION --fixture-migrate
    expect_sql "select count(*) from db_migration where mtype = 'V' and mstatus = 'SUCCESS' and mversion in ('1.0','2.0')" 2
    expect_sql 'select count(*) from customer where email is null' 0
    run_native MIGRATION --fixture-migrate
    expect_sql "select count(*) from db_migration where mtype = 'V'" 2

    select_db "$backend_name" upgrade
    if ! "$java_bin" -cp "$classes:$work/jvm/BOOT-INF/lib/*" dev.praml.spike.nativefixture.Fixture --fixture-migrate >"$work/jvm.log" 2>&1; then
        echo "JVM V1 migration failed ($backend):" >&2; tail -80 "$work/jvm.log" >&2; exit 1
    fi
    grep -q 'MIGRATION PASS' "$work/jvm.log"
    expect_sql "select count(*) from db_migration where mtype = 'V' and mversion = '1.0' and mstatus = 'SUCCESS'" 1
    expect_sql "select count(*) from db_migration where mtype = 'V'" 1
    sql "insert into customer(id,name) values (42,'preserved')" >/dev/null
    run_native MIGRATION --fixture-migrate
    expect_sql "select count(*) from db_migration where mtype = 'V' and mstatus = 'SUCCESS' and mversion in ('1.0','2.0')" 2
    expect_sql "select count(*) from db_migration where mtype = 'V'" 2
    expect_sql 'select count(*) from customer' 1
    expect_sql "select count(*) from customer where id=42 and name='preserved' and email is null" 1
    sql "update customer set email='fixture@example.invalid' where id=42" >/dev/null
    run_native MIGRATION --fixture-migrate
    expect_sql "select count(*) from customer where id=42 and name='preserved' and email='fixture@example.invalid'" 1
    expect_sql "select count(*) from db_migration where mtype = 'V'" 2

    select_db "$backend_name" crud
    run_native 'NATIVE FIXTURE'
    expect_sql 'select count(*) from customer' 0
    expect_sql "select count(*) from audit_entry where message='saved'" 1
    if "$native" --fixture-fail >"$work/negative.log" 2>&1; then
        echo "Negative control unexpectedly succeeded ($backend)" >&2; exit 1
    fi
    grep -q 'intentional negative control' "$work/negative.log" || { echo "Negative failed for wrong reason ($backend)" >&2; tail -80 "$work/negative.log" >&2; exit 1; }
    expect_sql 'select count(*) from customer' 0
    expect_sql 'select count(*) from audit_entry' 1
    echo "PASS $backend_name fresh, V1 upgrade, repeat, CRUD and negative"
done
