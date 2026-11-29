#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
: "${GRAALVM_HOME:?Set GRAALVM_HOME to GraalVM CE 25 or newer}"
: "${JAVA_HOME:?Set JAVA_HOME to JDK 25 or newer}"
TMPDIR="${TMPDIR:-/var/tmp}"
mkdir -p "$TMPDIR"
OUT="${1:-$(mktemp -d "$TMPDIR/baseline-jpms-native.XXXXXX")}"
if [[ -d "$OUT" && -n "$(find "$OUT" -mindepth 1 -maxdepth 1 -print -quit)" ]]; then
    echo "Output directory must be empty: $OUT" >&2
    exit 1
fi
CLASSES="$OUT/classes"
IMAGE_TMP="$OUT/native-image-tmp"

mkdir -p "$TMPDIR" "$CLASSES" "$IMAGE_TMP"
export TMPDIR
export JAVA_TOOL_OPTIONS="-Djava.io.tmpdir=$TMPDIR -XX:-UsePerfData"
"$JAVA_HOME/bin/javac" -d "$CLASSES" "$ROOT/module-info.java" "$ROOT/Main.java"

printf '%s\n' 'JDK module-path launch:'
"$JAVA_HOME/bin/java" --module-path "$CLASSES" --module dev.praml.jpmsnative/dev.praml.jpmsnative.Main

printf '%s\n' 'Building native executable from explicit named module:'
"$GRAALVM_HOME/bin/native-image" \
    -J-Xmx2g \
    --parallelism=2 \
    -H:+UnlockExperimentalVMOptions \
    -H:TempDirectory="$IMAGE_TMP" \
    -H:-UnlockExperimentalVMOptions \
    --module-path "$CLASSES" \
    --module dev.praml.jpmsnative/dev.praml.jpmsnative.Main \
    -o "$OUT/jpms-native-probe"

printf '%s\n' 'Native executable:'
"$OUT/jpms-native-probe"
