#!/usr/bin/env python3
"""Run issue #1 experiments; success means assertions held, not Baseline conformance."""

import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import time
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
PIT = "org.pitest:pitest-maven:1.30.2:mutationCoverage"
FORMAT_IMAGE = "baseline-java25-formatter:idea-2025.2.6.5"
IDE_BUILD = "IC-252.28539.166"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def run(output, label, command, *, cwd=ROOT, status=0, markers=(), env=None, timeout=300):
    log = output / f"{label}.log"
    start = time.monotonic()
    with log.open("wb") as handle:
        process = subprocess.run(command, cwd=cwd, env=env, stdout=handle, stderr=subprocess.STDOUT, timeout=timeout)
    text = log.read_text(encoding="utf-8", errors="replace")
    print(f"{label}: {time.monotonic() - start:.2f}s, exit {process.returncode} ({log.name})", flush=True)
    require(process.returncode == status, f"{log}: expected exit {status}, got {process.returncode}")
    for marker in markers:
        require(marker in text, f"{log}: missing {marker!r}")
    return text


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def copy_fixture(output, name):
    return shutil.copytree(ROOT / "fixture", output / name, ignore=shutil.ignore_patterns("target"))


def maven_runner(output, maven_home, java_home):
    home = output / "maven-home-state"
    home.mkdir()
    # Do not inherit ambient credentials, Maven launch flags, settings or a populated repository.
    env = {"HOME": str(home), "JAVA_HOME": str(java_home), "PATH": f"{java_home / 'bin'}:{os.defpath}",
           "LC_ALL": "C.UTF-8", "TZ": "UTC", "MAVEN_SKIP_RC": "true"}
    settings = output / "settings.xml"
    settings.write_text("<settings/>\n", encoding="utf-8")
    mvn = [str(maven_home / "bin/mvn"), "-B", "-ntp", "-Dstyle.color=never", "-s", str(settings), "-gs",
           str(settings), f"-Duser.home={home}", f"-Dmaven.repo.local={output / 'repository'}"]
    run(output, "maven-version", [*mvn, "--version"], env=env,
        markers=("Apache Maven 4.0.0-rc-7 ", "Java version: 25.0.5.1", "Azul Systems"))

    def build(label, work, *args, extra_env=None, **kwargs):
        return run(output, label, [*mvn, *args], cwd=work, env={**env, **(extra_env or {})}, **kwargs)

    return build


def patch_pom(work, old, new):
    pom = work / "pom.xml"
    source = pom.read_text(encoding="utf-8")
    require(source.count(old) == 1, "Expected exactly one POM fragment to patch")
    pom.write_text(source.replace(old, new), encoding="utf-8")


def verify_build(output, build):
    first = copy_fixture(output, "fixture-cold")
    positive = ("Tests run: 3, Failures: 0, Errors: 0, Skipped: 0", "All coverage checks have been met.")
    build("build-cold", first, "clean", "verify", markers=positive)
    second = copy_fixture(output, "fixture-warm")
    name = "java25-fixture-0.0.1-SNAPSHOT.jar"
    jar_hash = digest(first / "target" / name)
    for sample in range(1, 4):
        build(f"build-warm-{sample}", second, "-o", "clean", "verify", markers=positive)
        require(jar_hash == digest(second / "target" / name), "JARs differ between workspaces")
    with ZipFile(first / "target" / name) as jar:
        classes = [jar.read(entry) for entry in jar.namelist() if entry.endswith(".class")]
    require(len(classes) == 2 and all(binary[4:8] == b"\x00\x00\x00\x45" for binary in classes),
            "Expected two Java 25 class files (major 69, non-preview)")
    print(f"Reproducible fixture JAR SHA-256: {jar_hash}", flush=True)
    jacoco = ET.parse(second / "target/site/jacoco/jacoco.xml").getroot()
    for counter in jacoco.findall("counter"):
        if counter.attrib["type"] in ("LINE", "BRANCH"):
            print(f"JaCoCo: {counter.attrib}", flush=True)

    build("pit-positive", second, PIT, markers=("BUILD SUCCESS",))
    mutations = ET.parse(second / "target/pit-reports/mutations.xml").getroot().findall("mutation")
    killed = sum(m.get("status") == "KILLED" for m in mutations)
    require(mutations and 100 * killed >= 75 * len(mutations), "PIT score below 75% or missing mutants")
    print(f"PIT: {killed}/{len(mutations)} killed", flush=True)
    build("local-install", second, "install", markers=("BUILD SUCCESS",))
    installed = output / "repository/dev/praml/spike/java25-fixture/0.0.1-SNAPSHOT"
    require(digest(installed / name) == jar_hash, "Installed JAR differs")
    pom = ET.parse(installed / name.replace(".jar", ".pom"))
    require(pom.findtext("{*}modelVersion") == "4.0.0", "Unexpected installed POM model")

    strict = copy_fixture(output, "strict")
    patch_pom(strict, "<arg>-Xlint:all,-processing</arg>", "<arg>-Xlint:all</arg>")
    build("strict-processing-control", strict, "-o", "clean", "verify", status=1,
          markers=("[processing] No processor claimed", "warnings found and -Werror specified"))
    broken = copy_fixture(output, "broken-processor")
    patch_pom(broken, "lombok.launch.AnnotationProcessorHider$AnnotationProcessor", "fixture.MissingProcessor")
    build("broken-processor", broken, "-o", "compile", status=1,
          markers=("Annotation processor 'fixture.MissingProcessor' not found",))

    cases = {
        "RefEq": ("[ReferenceEquality]",),
        "NullReturn": ("[NullAway]", "returning @Nullable"),
        "RawType": ("[rawtypes]", "warnings found and -Werror specified"),
        "DeprecatedCall": ("[deprecation]", "warnings found and -Werror specified"),
    }
    for variant, markers in cases.items():
        work = copy_fixture(output, variant)
        shutil.copyfile(ROOT / f"negatives/{variant}.java.txt", work / f"src/main/java/dev/praml/spike/{variant}.java")
        build(variant, work, "-o", "compile", status=1, markers=markers)

    thin = copy_fixture(output, "weak-tests")
    shutil.copyfile(ROOT / "negatives/SampleTest.java.txt", thin / "src/test/java/dev/praml/spike/SampleTest.java")
    build("jacoco-negative", thin, "-o", "verify", status=1,
          markers=("Tests run: 1, Failures: 0, Errors: 0", "lines covered ratio is", "branches covered ratio is"))
    build("pit-negative", thin, "-o", PIT, status=1, markers=("Mutation score of ", "below threshold of 75"))


def docker_formatter(output, idea_home):
    require(os.getuid() != 0, "Run the formatter probe as a non-root host user")
    require((idea_home / "build.txt").read_text().strip() == IDE_BUILD, "Wrong IntelliJ build")
    state = output / "idea-state"
    state.mkdir()

    def format_java(label, work, count, *, dry=True, status=0, markers=()):
        command = ["docker", "run", "--rm", "--network=none", "--cap-drop=ALL", "--security-opt=no-new-privileges",
                   "--user", f"{os.getuid()}:{os.getgid()}", "-v", f"{idea_home}:/idea:ro", "-v", f"{state}:/state",
                   "-v", f"{work}:/work", "-v", f"{ROOT / 'style/baseline-java.xml'}:/style.xml:ro", FORMAT_IMAGE]
        if dry:
            command.append("-dry")
        command += ["-s", "/style.xml", "-r", "-m", "*.java", "-charset", "UTF-8", "/work"]
        return run(output, label, command, timeout=90, status=status,
                   markers=(IDE_BUILD, f"{count} file(s) {'checked' if dry else 'formatted'}.", *markers))

    return format_java


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", choices=("build", "style", "sonar"))
    parser.add_argument("output", type=Path, help="new directory for isolated runs and logs")
    parser.add_argument("--maven-home", type=Path)
    parser.add_argument("--java-home", type=Path)
    parser.add_argument("--idea-home", type=Path)
    args = parser.parse_args()
    if not args.maven_home or not args.java_home:
        parser.error("--maven-home and --java-home are required")
    if args.suite == "style" and not args.idea_home:
        parser.error("--idea-home is required for style")
    output = args.output.resolve()
    output.mkdir(mode=0o700)
    build = maven_runner(output, args.maven_home.resolve(), args.java_home.resolve())
    if args.suite == "build":
        verify_build(output, build)
    elif args.suite == "style":
        from style_probe import verify_style
        verify_style(output, build, docker_formatter(output, args.idea_home.resolve()))
    else:
        from sonar_probe import verify_sonar
        verify_sonar(output, build, args.java_home.resolve())
    print(f"{args.suite} experiment assertions passed (not a Baseline gate).")


if __name__ == "__main__":
    main()
