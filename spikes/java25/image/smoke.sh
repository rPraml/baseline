#!/usr/bin/env bash
set -euo pipefail

image=${1:-baseline-java25-formatter:0.1.1-idea.2025.2.6.5}
spike=$(cd -- "$(dirname -- "$0")/.." && pwd)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
mkdir -m 755 "$work/src"
canonical=$spike/fixture/src/main/java/dev/praml/spike/Java25.java
cp "$canonical" "$work/src/Java25.java"
cp "$spike/style/Layout.java.txt" "$work/src/Layout.java"
chmod a+r "$work/src/"*.java

TIMEFORMAT='%3R s'
run() {
    local mode=$1 mount="type=bind,source=$work/src,target=/work"
    local -a user=()
    if [[ $mode == write ]]; then
        user=(--user "$(id -u):$(id -g)")
    else
        mount+=,readonly
    fi
    time docker run --rm --network=none --cap-drop=ALL --security-opt=no-new-privileges \
        --read-only --tmpfs /tmp:rw,exec,nosuid,nodev,mode=1777,size=512m \
        "${user[@]}" --mount "$mount" "$image" "$mode"
}

[[ $(id -u) != 0 ]]
[[ $(docker image inspect --format '{{.Config.User}}' "$image") == 65534:65534 ]]
run check >"$work/positive.log"
grep -F 'IC-252.28539.166' "$work/positive.log"
grep -F '2 file(s) are well formed.' "$work/positive.log"
cmp "$canonical" "$work/src/Java25.java"

sed 's/        super();/  super ( );/' "$canonical" >"$work/src/Java25.java"
cp "$work/src/Java25.java" "$work/before.java"
status=0
run check >"$work/negative.log" || status=$?
[[ $status == 1 ]]
grep -F 'Java25.java...Needs reformatting' "$work/negative.log"
cmp "$work/before.java" "$work/src/Java25.java"

run write >"$work/write.log"
grep -F '2 file(s) formatted.' "$work/write.log"
cmp "$canonical" "$work/src/Java25.java"
run check >"$work/recheck.log"
grep -F '2 file(s) are well formed.' "$work/recheck.log"
run write >"$work/rewrite.log"
cmp "$canonical" "$work/src/Java25.java"
cmp "$spike/style/Layout.java.txt" "$work/src/Layout.java"
printf '%s\n' 'PASS: canonical check, negative read-only check, repair, and byte-identical second write'
