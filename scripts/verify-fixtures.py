#!/usr/bin/env python3
"""Build/install both parents and verify isolated intentional-failure consumers."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from java_fixture_versions import boot_version, pit_version

ROOT = Path(__file__).resolve().parents[1]
NEGATIVE = ROOT / "fixtures/negative"
CASES = {
    "rawtypes": "rawtypes",
    "deprecated": "deprecated",
    "error-prone": "ReferenceEquality",
    "nullaway": "NullAway",
    "checkstyle": "AvoidStarImport",
    "processor": "Intentional broken processor fixture",
    "coverage": "Coverage checks have not been met",
}


def run(command: list[str], *, env: dict[str, str], log: Path, expected: int = 0, marker: str | None = None) -> str:
    result = subprocess.run(command, cwd=ROOT, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log.write_text(result.stdout, encoding="utf-8")
    if result.returncode != expected or (marker and marker.lower() not in result.stdout.lower()):
        excerpt = result.stdout[-12000:]
        raise RuntimeError(
            f"Command exit {result.returncode}, expected {expected}; marker={marker!r}\n"
            f"Command: {' '.join(command)}\nLog: {log}\n{excerpt}"
        )
    return result.stdout


def executed_tests() -> int:
    count = 0
    reports = []
    for module in ("processor", "broken-processor", "generic-positive", "spring-boot-positive"):
        for kind in ("surefire", "failsafe"):
            reports.extend((ROOT / "fixtures" / module / "target" / f"{kind}-reports").glob("TEST-*.xml"))
    for report in reports:
        suite = ET.parse(report).getroot()
        count += int(suite.attrib.get("tests", "0"))
        if any(int(suite.attrib.get(key, "0")) for key in ("errors", "failures", "skipped")):
            raise RuntimeError(f"Test report is not clean: {report}")
    if count < 1:
        raise RuntimeError("No JUnit test reports were produced")
    return count


def artifact_hashes() -> dict[str, str]:
    result = {}
    for module in (ROOT / "baseline-checkstyle", ROOT / "fixtures/processor", ROOT / "fixtures/broken-processor",
                   ROOT / "fixtures/generic-positive", ROOT / "fixtures/spring-boot-positive"):
        for jar in sorted((module / "target").glob("*.jar")):
            if jar.name.endswith("-sources.jar") or jar.name.endswith("-javadoc.jar"):
                continue
            result[str(jar.relative_to(ROOT))] = hashlib.sha256(jar.read_bytes()).hexdigest()
    if len(result) != 5:
        raise RuntimeError(f"Expected five fixture/config JARs, found {len(result)}: {sorted(result)}")
    return result


def prepare_case(tmp: Path, name: str) -> tuple[Path, bool]:
    project = tmp / name
    shutil.copytree(NEGATIVE, project, ignore=shutil.ignore_patterns("cases", "target", "__pycache__"))
    sources = project / "src/main/java/dev/praml/negative"
    tests = project / "src/test/java/dev/praml/negative"
    sources.mkdir(parents=True, exist_ok=True)
    source = NEGATIVE / "cases" / f"{name}.java.txt"
    if not source.exists():
        raise RuntimeError(f"Missing negative source fixture: {source}")
    target_name = {"coverage": "CoverageTarget.java", "pitest": "MutationTarget.java"}.get(name, "Broken.java")
    shutil.copyfile(source, sources / target_name)
    if name == "deprecated":
        shutil.copyfile(NEGATIVE / "cases/deprecated-client.java.txt", sources / "DeprecatedClient.java")
    if name in ("coverage", "pitest"):
        tests.mkdir(parents=True, exist_ok=True)
        test_name = "CoverageTargetTest.java" if name == "coverage" else "MutationTargetTest.java"
        shutil.copyfile(NEGATIVE / f"cases/{name}-test.java.txt", tests / test_name)
    return project / "pom.xml", name == "processor"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--maven", required=True, type=Path, help="absolute Maven 4.0.0-rc-7 executable")
    parser.add_argument("--java", required=True, type=Path, help="Java 25 executable")
    parser.add_argument("--repository", required=True, type=Path, help="isolated local Maven repository (no private settings)")
    parser.add_argument("--work-dir", type=Path, help="private scratch directory for logs and temporary consumers")
    parser.add_argument("--keep-work", action="store_true", help="retain logs and temporary consumers after success")
    args = parser.parse_args()
    maven = args.maven.resolve(strict=True)
    java = args.java.resolve(strict=True)
    repository = args.repository.resolve()
    repository.mkdir(parents=True, exist_ok=True)
    java_home = java.parent.parent
    if not (java_home / "release").is_file() or not java.is_file():
        raise RuntimeError(f"Expected an installed JDK at {java_home}")
    if args.work_dir:
        work = args.work_dir.resolve()
        work.mkdir(parents=True, exist_ok=True, mode=0o700)
        scratch = Path(tempfile.mkdtemp(prefix="fixtures-", dir=work))
    else:
        scratch = Path(tempfile.mkdtemp(prefix="baseline-fixtures-", dir=Path.home()))
    settings = scratch / "settings.xml"
    settings.write_text("<settings><interactiveMode>false</interactiveMode></settings>\n", encoding="utf-8")
    env = {
        "PATH": f"{java_home / 'bin'}:/usr/bin:/bin",
        "HOME": str(Path.home()),
        "JAVA_HOME": str(java_home),
        "LC_ALL": "C.UTF-8",
        "TZ": "UTC",
        "TMPDIR": str(args.work_dir.resolve() if args.work_dir else Path.home() / "tmp"),
        "JAVA_TOOL_OPTIONS": "",
    }
    temp_dir = Path(env["TMPDIR"])
    temp_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    env["JAVA_TOOL_OPTIONS"] = f"-Djava.io.tmpdir={temp_dir} -XX:-UsePerfData"
    common = [str(maven), "-B", "-ntp", "--global-settings", str(settings),
              "--settings", str(settings), f"-Dmaven.repo.local={repository}"]
    try:
        ordinary_log = scratch / "reactor-ordinary.log"
        started = time.monotonic()
        run(common + ["clean", "install"], env=env, log=ordinary_log)
        ordinary_seconds = time.monotonic() - started
        commit = run(["git", "rev-parse", "--verify", "HEAD^{commit}"], env=env, log=scratch / "git-head.log").strip()
        timestamp = run(["git", "show", "-s", "--format=%ct", commit], env=env, log=scratch / "git-timestamp.log").strip()
        if not commit or not timestamp.isdigit():
            raise RuntimeError(f"Could not verify HEAD commit timestamp: {commit!r} {timestamp!r}")
        reproducible = common + [f"-Dproject.build.outputTimestamp={timestamp}"]
        first_log = scratch / "reactor-timestamp-first.log"
        started = time.monotonic()
        run(reproducible + ["clean", "install"], env=env, log=first_log)
        first_seconds = time.monotonic() - started
        first_hashes = artifact_hashes()
        second_log = scratch / "reactor-timestamp-second.log"
        started = time.monotonic()
        run(reproducible + ["-o", "clean", "install"], env=env, log=second_log)
        second_seconds = time.monotonic() - started
        second_hashes = artifact_hashes()
        test_count = executed_tests()
        if first_hashes != second_hashes:
            raise RuntimeError(f"Timestamped clean-build artifacts are not byte-identical:\n{first_hashes}\n{second_hashes}")
        print(
            f"PASS reactor: ordinary clean install ({ordinary_seconds:.2f}s, no timestamp override); "
            f"{test_count} JUnit tests; {len(first_hashes)} JARs byte-identical across two timestamped clean installs "
            f"(commit {commit[:12]}, timestamp {timestamp}; {first_seconds:.2f}s / {second_seconds:.2f}s)"
        )

        offline = common + ["-o"]
        for name, marker in CASES.items():
            pom, enable_profile = prepare_case(scratch, name)
            command = offline + (["-Pbroken-processor"] if enable_profile else []) + ["-f", str(pom), "clean", "verify"]
            log = scratch / f"negative-{name}.log"
            run(command, env=env, log=log, expected=1, marker=marker)
            print(f"PASS negative/{name}: expected failure marker {marker!r}")

        unmarked_root = scratch / "unmarked-control"
        unmarked_root.mkdir()
        unmarked_pom, _ = prepare_case(unmarked_root, "nullaway")
        unmarked_java = unmarked_pom.parent / "src/main/java/dev/praml/negative/Broken.java"
        unmarked_java.write_text(unmarked_java.read_text(encoding="utf-8").replace("@NullMarked\n", ""), encoding="utf-8")
        run(offline + ["-f", str(unmarked_pom), "clean", "compile"], env=env,
            log=scratch / "nullaway-unmarked-control.log")
        print("OBSERVED NullAway: unmarked nullable-return control compiled; scope is not enforced")

        for module in ("generic-positive", "spring-boot-positive"):
            project = scratch / f"installed-{module}"
            shutil.copytree(ROOT / "fixtures" / module, project, ignore=shutil.ignore_patterns("target"))
            output = run(offline + ["-f", str(project / "pom.xml"), "clean", "verify"],
                         env=env, log=scratch / f"installed-{module}.log")
            if module == "spring-boot-positive" and f"spring-boot:{boot_version()}:repackage" not in output:
                raise RuntimeError("Installed Spring parent did not run the consumer-selected Boot repackage")
            print(f"PASS installed consumer/{module}: isolated clean verify using local parent POMs")

        multi = scratch / "multi-module"
        shutil.copytree(ROOT / "fixtures/multi-module", multi, ignore=shutil.ignore_patterns("target"))
        multi_pom = multi / "pom.xml"
        multi_output = run(offline + ["-f", str(multi_pom), "clean", "verify"],
                           env=env, log=scratch / "multi-positive.log")
        for module in ("catalog", "checkout"):
            if not (multi / module / "target/site/jacoco/jacoco.xml").is_file():
                raise RuntimeError(f"Multi-module consumer produced no coverage report for {module}")
            reports = list((multi / module / "target/surefire-reports").glob("TEST-*.xml"))
            if not reports or not any(int(ET.parse(report).getroot().get("tests", "0")) > 0 for report in reports):
                raise RuntimeError(f"Multi-module consumer ran no unit tests for {module}")
            for report in reports:
                suite = ET.parse(report).getroot()
                if any(int(suite.get(key, "0")) for key in ("errors", "failures", "skipped")):
                    raise RuntimeError(f"Multi-module test report not clean: {report}")
        if multi_output.count("All coverage checks have been met.") < 2:
            raise RuntimeError("Multi-module coverage checks did not report success for both Java modules")
        if not (multi / "resources/target/resources-1.0-SNAPSHOT.jar").is_file():
            raise RuntimeError("Resource-only module did not produce its artifact")
        if list((multi / "resources/target/classes").rglob("*.class")):
            raise RuntimeError("Resource-only fixture unexpectedly contains production classes")
        with ZipFile(multi / "resources/target/resources-1.0-SNAPSHOT.jar") as jar:
            if any(name.endswith(".class") for name in jar.namelist()):
                raise RuntimeError("Resource-only artifact unexpectedly contains production classes")
        if "BUILD SUCCESS" not in multi_output:
            raise RuntimeError("Multi-module consumer did not complete successfully")
        multi_negative = run(offline + ["-f", str(multi_pom), "-Pnegative", "clean", "verify"],
                             env=env, log=scratch / "multi-negative.log", expected=1,
                             marker="Coverage checks have not been met")
        if "Rule violated for bundle uncovered" not in multi_negative:
            raise RuntimeError("Multi-module coverage control failed in the wrong module")
        run(offline + ["-f", str(multi_pom), "-Pno-tests", "clean", "verify"],
            env=env, log=scratch / "multi-no-tests.log", expected=1, marker="project no-tests: No tests to run!")
        print("PASS multi-module: tested modules, resource-only N/A, coverage and no-tests controls")

        effective = scratch / "spring-boot-effective-pom.xml"
        run(common + ["-f", str(ROOT / "fixtures/spring-boot-positive/pom.xml"),
                      "org.apache.maven.plugins:maven-help-plugin:3.5.1:effective-pom",
                      f"-Doutput={effective}"], env=env, log=scratch / "effective-pom.log")
        ns = {"m": "http://maven.apache.org/POM/4.0.0"}
        model = ET.parse(effective).getroot()
        dependencies = model.findall("./m:dependencyManagement/m:dependencies/m:dependency", ns)
        if not any(dep.findtext("m:groupId", namespaces=ns) == "org.springframework.boot"
                   and dep.findtext("m:artifactId", namespaces=ns) == "spring-boot-starter"
                   and dep.findtext("m:version", namespaces=ns) == boot_version() for dep in dependencies):
            raise RuntimeError(f"Effective BOM did not manage spring-boot-starter at {boot_version()}")
        plugins = model.findall("./m:build/m:plugins/m:plugin", ns)
        boot = next((p for p in plugins if p.findtext("m:artifactId", namespaces=ns) == "spring-boot-maven-plugin"), None)
        if boot is None or boot.findtext("m:version", namespaces=ns) != boot_version() or not any(
            goal.text == "repackage" for goal in boot.findall("./m:executions/m:execution/m:goals/m:goal", ns)
        ):
            raise RuntimeError("Effective Boot plugin version or repackage execution missing")
        if not any(p.findtext("m:artifactId", namespaces=ns) == "maven-compiler-plugin" for p in plugins):
            raise RuntimeError("Effective compiler plugin missing")
        print(f"PASS Spring Boot effective POM: consumer-selected Boot {boot_version()} and inherited plugin defaults")

        pitest = f"org.pitest:pitest-maven:{pit_version()}:mutationCoverage"
        positive_pom = ROOT / "fixtures/generic-positive/pom.xml"
        pit_failure = None
        try:
            run(common + ["-f", str(positive_pom), "-Pbaseline-pitest", pitest],
                env=env, log=scratch / "pitest-positive.log", marker="BUILD SUCCESS")
        except RuntimeError as failure:
            pit_failure = failure
            print("FAIL PIT positive; retaining the gate failure while exercising the remaining negative control")
        else:
            print("PASS PIT positive: generic fixture meets the unchanged 75% mutation threshold")
        negative_pom, _ = prepare_case(scratch, "pitest")
        run(offline + ["-f", str(negative_pom), "clean", "test"],
            env=env, log=scratch / "pitest-negative-test.log")
        run(offline + ["-f", str(negative_pom), "-Pbaseline-pitest", pitest],
            env=env, log=scratch / "pitest-negative.log", expected=1, marker="Mutation score")
        print("PASS PIT negative: weak assertion rejected by the unchanged mutation threshold")
        if pit_failure:
            raise pit_failure
    except Exception:
        print(f"Failure evidence retained at {scratch}")
        raise
    else:
        if args.keep_work:
            print(f"Successful-run evidence retained at {scratch}")
        else:
            shutil.rmtree(scratch)
        print("No deployment, publication, release, or consumer repository changes performed.")


if __name__ == "__main__":
    main()
