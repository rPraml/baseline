#!/bin/sh
set -eu

MAVEN_VERSION=4.0.0-rc-7
MAVEN_ARCHIVE="apache-maven-${MAVEN_VERSION}-bin.tar.gz"
MAVEN_SHA512=17b886c0ffb7ec225e514afa8179b3143d855d196cfbb4607ece6272a9b4f51501a389438ab6841b393a4b1391a1b714f07f450daba1951f53f732b400338184
MAVEN_USER_HOME=${MAVEN_USER_HOME:-"${HOME:?HOME must be set}/.m2"}
DIST_DIR="$MAVEN_USER_HOME/wrapper/dists/apache-maven-${MAVEN_VERSION}"
MAVEN="$DIST_DIR/bin/mvn"

if [ ! -x "$MAVEN" ]; then
    command -v curl >/dev/null 2>&1 || {
        echo 'curl is required to bootstrap Maven.' >&2
        exit 2
    }
    command -v sha512sum >/dev/null 2>&1 || {
        echo 'sha512sum is required to verify Maven.' >&2
        exit 2
    }
    mkdir -p "$(dirname "$DIST_DIR")"
    lock="$DIST_DIR.lock"
    attempts=0
    until mkdir "$lock" 2>/dev/null; do
        if [ -x "$MAVEN" ]; then
            break
        fi
        attempts=$((attempts + 1))
        [ "$attempts" -lt 120 ] || {
            echo 'Timed out waiting for Maven bootstrap lock.' >&2
            exit 2
        }
        sleep 1
    done
    if [ ! -x "$MAVEN" ]; then
        tmp=$(mktemp -d "$(dirname "$DIST_DIR")/.maven.${MAVEN_VERSION}.XXXXXX")
        trap 'rm -rf "$tmp"; rmdir "$lock" 2>/dev/null || true' EXIT HUP INT TERM
        curl --fail --location --silent --show-error \
            "https://repo.maven.apache.org/maven2/org/apache/maven/apache-maven/${MAVEN_VERSION}/${MAVEN_ARCHIVE}" \
            -o "$tmp/$MAVEN_ARCHIVE"
        printf '%s  %s\n' "$MAVEN_SHA512" "$tmp/$MAVEN_ARCHIVE" | sha512sum --check -
        mkdir "$tmp/unpacked"
        tar -xzf "$tmp/$MAVEN_ARCHIVE" --strip-components=1 -C "$tmp/unpacked"
        mv "$tmp/unpacked" "$DIST_DIR"
        rm -rf "$tmp"
        rmdir "$lock"
        trap - EXIT HUP INT TERM
    fi
fi

exec "$MAVEN" "$@"
