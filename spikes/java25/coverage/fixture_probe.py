#!/usr/bin/env python3
"""Run the round-9 experiment with local cached Java, Maven and Maven artifacts only."""

import argparse
import hashlib
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import time

from changed_coverage import read_report
from test_changed_coverage import Repo


HERE = Path(__file__).resolve().parent
JAVA_HOME = "zulu25.38.201-ca-jdk25.0.5.1-linux_x64"
MAVEN_HOME = "apache-maven-4.0.0-rc-7"
REPORT = Path("target/site/jacoco/jacoco.xml")
PKG = Path("dev/praml/spike")
ENV = {"PATH": os.defpath, "LC_ALL": "C.UTF-8", "TZ": "UTC", "MAVEN_SKIP_RC": "true"}


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def run(label, command, cwd, env, *, expected=0, markers=(), timeout=180):
    start = time.monotonic()
    log = cwd.parent / f"{label}.log"
    with log.open("wb") as handle:
        result = subprocess.run(command, cwd=cwd, env=env, stdout=handle, stderr=subprocess.STDOUT,
                                timeout=timeout, check=False)
    print(f"{label}: {time.monotonic() - start:.3f}s, exit {result.returncode} ({log})", flush=True)
    output = log.read_text(encoding="utf-8", errors="replace")
    require(result.returncode == expected and all(marker in output for marker in markers),
            f"unexpected {label} result; see {log}")
    return output


def change(path, old, new):
    original = path.read_text(encoding="utf-8")
    require(original.count(old) == 1, f"fixture changed: {path}")
    path.write_text(original.replace(old, new), encoding="utf-8")


def counter_pair(report):
    rows = [pair for source in read_report(report, digest(report)).values() for pair in source.values()]
    return sum(ci > 0 for _, ci in rows), sum(mi + ci > 0 for mi, ci in rows)


def probe(output, cache, review):
    maven = cache / MAVEN_HOME / "bin/mvn"
    java = cache / JAVA_HOME
    for label, expected in (("fixture-warm", (8, 8)), ("weak-tests", (1, 8))):
        pair = counter_pair(review / label / REPORT)
        require(pair == expected, f"unexpected cached {label} counters: {pair}")
        print(f"cached {label}: {pair[0]}/{pair[1]} executable lines covered (format check only)", flush=True)

    source = output / "objects"
    shutil.copytree(HERE.parent / "fixture", source, ignore=shutil.ignore_patterns("target"))
    history = Repo(source)
    base = history.snapshot("base fixture")
    change(source / "src/main/java" / PKG / "Java25.java", "        return size;\n    }\n",
           "        return Math.max(size, 0);\n    }\n\n"
           "    public int doubledSize() {\n        return size * 2;\n    }\n")
    negative = history.snapshot("production edits without the added assertion", base)
    change(source / "src/test/java" / PKG / "SampleTest.java", "        assertEquals(1, new Java25(1).size());\n",
           "        assertEquals(1, new Java25(1).size());\n        assertEquals(2, new Java25(1).doubledSize());\n")
    positive = history.snapshot("production edits with the added assertion", base)

    java_source = source / "src/main/java" / PKG / "Java25.java"
    change(java_source, "    private final int size;", "    private static final int CEILING = 10;\n    private final int size;")
    change(java_source, "this.size = Math.max(size, 0);", "this.size = Math.min(Math.max(size, 0), CEILING);")
    constant_base = history.snapshot("constant used by constructor", positive)
    change(java_source, "CEILING = 10;", "CEILING = 9;")
    constant_head = history.snapshot("changed inlined constant", constant_base)

    # The existing dependency cache is not modified. Blank settings and offline mode are mandatory.
    local_repo = output / "repository"
    shutil.copytree(review / "repository", local_repo)
    home = output / "home"
    home.mkdir()
    settings = output / "settings.xml"
    settings.write_text("<settings/>\n", encoding="utf-8")
    env = {**ENV, "HOME": str(home), "JAVA_HOME": str(java), "PATH": f"{java / 'bin'}:{os.defpath}"}
    mvn = [str(maven), "-o", "-B", "-ntp", "-Dstyle.color=never", "-s", str(settings), "-gs", str(settings),
           f"-Duser.home={home}", f"-Dmaven.repo.local={local_repo}"]
    run("tool-version", [*mvn, "--version"], source, env,
        markers=("Apache Maven 4.0.0-rc-7 ", "Java version: 25.0.5.1", "Azul Systems"))

    def check(label, head, report, built_head, expected, marker, against=base):
        result = run(label, [sys.executable, "-B", str(HERE / "changed_coverage.py"), "--repo", str(source),
                             "--source-root", "src/main/java", "--base", against, "--head", head, "--report",
                             str(report), "--report-head", built_head, "--report-sha256", digest(report)],
                     source, env, expected=expected, markers=(marker,), timeout=30)
        print(result.strip(), flush=True)

    cases = (("positive", positive, 0, "PASS: 2/2", (9, 9), base),
             ("negative", negative, 1, "FAIL: 1/2", (8, 9), base),
             ("constant", constant_head, 0, "N/A: no changed executable Java lines", (9, 9), constant_base))
    for label, oid, status, marker, overall, against in cases:
        work = output / label
        work.mkdir()
        # Export the exact commit to a fresh work directory; no build outputs or Git worktree state are reused.
        with tarfile.open(fileobj=io.BytesIO(history.git.run("archive", "--format=tar", oid))) as snapshot:
            snapshot.extractall(work, filter="data")
        before = {p.relative_to(work): digest(p) for p in work.rglob("*") if p.is_file()}
        run(label + "-build", [*mvn, "clean", "verify"], work, env,
            markers=("Tests run: 3, Failures: 0, Errors: 0, Skipped: 0", "All coverage checks have been met.",
                     "BUILD SUCCESS"))
        after = {p.relative_to(work): digest(p) for p in work.rglob("*") if p.is_file()
                 and not p.relative_to(work).is_relative_to("target")
                 and not p.relative_to(work).is_relative_to(".mvn/target")}
        require(before == after, f"{label} build inputs changed")
        xml = work / REPORT
        require(counter_pair(xml) == overall, f"unexpected overall {label} line coverage")
        print(f"{label} overall line coverage: {overall[0]}/{overall[1]}", flush=True)
        if label == "constant":
            disassembly = run("constant-bytecode", [str(java / "bin/javap"), "-c",
                                                     str(work / "target/classes" / PKG / "Java25.class")], work, env)
            require(any(line.split()[-2:] == ["bipush", "9"] for line in disassembly.splitlines()),
                    "changed constant was not observed in the constructor bytecode")
        check(label + "-changed", oid, xml, oid, status, marker, against)
    check("stale-replay", negative, output / "positive" / REPORT, positive, 2, "report head differs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new scratch directory outside the current repository")
    parser.add_argument("--cache", type=Path, default=Path.home() / ".cache/baseline-spike")
    parser.add_argument("--baseline-build", type=Path, help="existing `probe.py build` output (default: <cache>/review-build)")
    args = parser.parse_args()
    output = args.output.resolve()
    require(not output.is_relative_to(HERE.parents[2]), "use an output directory outside the repository")
    output.mkdir(mode=0o700)
    probe(output, args.cache.resolve(), (args.baseline_build or args.cache / "review-build").resolve())


if __name__ == "__main__":
    main()
