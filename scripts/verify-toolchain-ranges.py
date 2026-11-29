#!/usr/bin/env python3
"""Verify Maven range semantics and real parent toolchain acceptance/rejection."""
from __future__ import annotations
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


def run(command: list[str], *, env: dict[str, str], expected: int = 0) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(command, cwd=ROOT, env=env, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT)
    if (result.returncode == 0) != (expected == 0):
        raise RuntimeError(f"exit {result.returncode}, expected {'success' if expected == 0 else 'failure'}: "
                           f"{' '.join(command)}\n{result.stdout[-12000:]}")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--java", type=Path, required=True)
    parser.add_argument("--maven", type=Path, required=True)
    parser.add_argument("--maven-home", type=Path, required=True)
    parser.add_argument("--repository", type=Path, required=True)
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--older-maven", type=Path, help="actual Maven 3 executable (run on the reference JDK)")
    args = parser.parse_args()
    java, mvn, home = (p.resolve(strict=True) for p in (args.java, args.maven, args.maven_home))
    repo, work = args.repository.resolve(), args.work_dir.resolve()
    work.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env.update(JAVA_HOME=str(java.parent.parent), PATH=f"{java.parent}:{env.get('PATH', '')}",
               MAVEN_HOME=str(home), TMPDIR=str(work),
               JAVA_TOOL_OPTIONS=f"-Djava.io.tmpdir={work} -XX:-UsePerfData")
    artifact, = (home / "lib").glob("maven-artifact-*.jar")
    ns = {"m": "http://maven.apache.org/POM/4.0.0"}
    pom = ET.parse(ROOT / "baseline-parent/pom.xml")
    maven_range = pom.findtext(".//m:requireMavenVersion/m:version", namespaces=ns)
    java_range = pom.findtext(".//m:requireJavaVersion/m:version", namespaces=ns)
    source = work / "RangeCheck.java"
    source.write_text('''import org.apache.maven.artifact.versioning.*;
public class RangeCheck {
 static void check(String range, String version, boolean expected) throws Exception {
  boolean actual = VersionRange.createFromVersionSpec(range).containsVersion(new DefaultArtifactVersion(version));
  if (actual != expected) throw new AssertionError(range + " vs " + version + ": " + actual);
 }
 public static void main(String[] args) throws Exception {
  String r="MAVEN_RANGE";
  check(r,"4.0.0-rc-7",true); check(r,"4.0.0-rc-6",false); check(r,"3.9.9",false);
  check(r,"4.0.0",true); check(r,"5.0.0",true); check(r,"6.0.0",true);
  String j="JAVA_RANGE"; check(j,"24",false); check(j,"25",true); check(j,"26",true); check(j,"30",true);
  System.out.println("PASS Maven VersionRange/DefaultArtifactVersion checks");
 }
}'''.replace('MAVEN_RANGE', maven_range).replace('JAVA_RANGE', java_range))
    run([str(java.with_name("javac")), "-cp", str(artifact), "-d", str(work), str(source)], env=env)
    print(run([str(java), "-cp", f"{work}{os.pathsep}{artifact}", "RangeCheck"], env=env).stdout.strip())
    # A source-bearing copy of the existing generic fixture exercises the inherited parent.
    fixture = ROOT / "fixtures/generic-positive"
    if not (fixture / "src/main/java/module-info.java").is_file():
        raise RuntimeError("generic-positive fixture must have a JPMS descriptor")
    with tempfile.TemporaryDirectory(prefix="toolchain-ranges-", dir=work) as tmp:
        copied = Path(tmp) / "fixture"
        shutil.copytree(fixture, copied, ignore=shutil.ignore_patterns("target", ".git"))
        settings = Path(tmp) / "settings.xml"
        settings.write_text("<settings/>\n")
        def build(java_home: Path, expected: int, executable: Path = mvn) -> str:
            runenv = env.copy()
            runenv.update(JAVA_HOME=str(java_home), PATH=f"{java_home / 'bin'}:{env.get('PATH', '')}",
                          JAVA_TOOL_OPTIONS=f"-Djava.io.tmpdir={work} -XX:-UsePerfData")
            cmd = [str(executable), *(["-o"] if executable == mvn else []), "-B", "-gs", str(settings), "-s", str(settings),
                   "-f", str(copied / "pom.xml"), "-Dmaven.repo.local=" + str(repo), "validate"]
            return run(cmd, env=runenv, expected=expected).stdout
        ref = java.parent.parent
        success = build(ref, 0)
        if "BUILD SUCCESS" not in success:
            raise RuntimeError("reference toolchain did not complete Maven validate")
        old = Path(os.environ.get("JAVA21_HOME", "/nonexistent"))
        if old.is_dir():
            rejected = build(old, 1)
            if "RequireJavaVersion" not in rejected:
                raise RuntimeError("Java 21 failed for an unexpected reason")
            print("PASS actual Java 21 rejected by parent")
        else:
            print("SKIP actual Java 21 rejection: set JAVA21_HOME to a Java 21 JDK")
        if args.older_maven:
            rejected = build(ref, 1, args.older_maven.resolve(strict=True))
            if "RequireMavenVersion" not in rejected:
                raise RuntimeError("Older Maven failed for an unexpected reason: " + rejected)
            print("PASS actual older Maven rejected by parent")
        print("PASS actual reference Java/Maven validate")
    version = run([str(java), "-version"], env=env).stdout.strip()
    print(f"Java: {version}; Maven command: {mvn}")

if __name__ == "__main__":
    main()
