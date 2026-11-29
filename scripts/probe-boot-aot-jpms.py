#!/usr/bin/env python3
"""Probe Boot AOT generation and actual named-module startup; technical blockers fail closed."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
from zipfile import ZipFile

from java_fixture_versions import boot_version, require_current_boot_archive

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--java", type=Path, required=True)
    parser.add_argument("--maven", type=Path, required=True)
    parser.add_argument("--repository", type=Path, required=True)
    parser.add_argument("--work-dir", type=Path, required=True)
    args = parser.parse_args()
    java = args.java.resolve(strict=True)
    work = args.work_dir.resolve()
    work.mkdir(parents=True, exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix="boot-aot-", dir=work))
    project = scratch / "project"
    shutil.copytree(ROOT / "fixtures/spring-boot-positive", project, ignore=shutil.ignore_patterns("target"))
    settings = scratch / "settings.xml"
    settings.write_text("<settings/>\n")
    env = {"HOME": str(Path.home()), "JAVA_HOME": str(java.parent.parent),
           "PATH": f"{java.parent}:/usr/bin:/bin", "LC_ALL": "C.UTF-8", "TZ": "UTC", "TMPDIR": str(work),
           "JAVA_TOOL_OPTIONS": f"-Djava.io.tmpdir={work} -XX:-UsePerfData"}
    command = [str(args.maven.resolve(strict=True)), "-B", "-ntp", "-gs", str(settings), "-s", str(settings),
               f"-Dmaven.repo.local={args.repository.resolve()}", "-f", str(project / "pom.xml"),
               "clean", "compile", f"org.springframework.boot:spring-boot-maven-plugin:{boot_version()}:process-aot"]
    started = time.monotonic()
    build = subprocess.run(command, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (scratch / "generation.log").write_text(build.stdout)
    print(f"Boot AOT generation exit={build.returncode}, {time.monotonic() - started:.2f}s; evidence: {scratch}")
    if build.returncode:
        print(build.stdout[-10000:])
        return 2
    libs = scratch / "libs"
    libs.mkdir()
    boot = ROOT / "fixtures/spring-boot-positive/target/spring-boot-positive-0.1.0-SNAPSHOT.jar"
    require_current_boot_archive(boot)
    with ZipFile(boot) as archive:
        for name in archive.namelist():
            if name.startswith("BOOT-INF/lib/") and name.endswith(".jar"):
                (libs / Path(name).name).write_bytes(archive.read(name))
    runtime = subprocess.run([str(java), "-Dspring.aot.enabled=true", "--module-path",
                              f"{project / 'target/classes'}{os.pathsep}{libs}",
                              "--add-modules", "ALL-MODULE-PATH", "--module",
                              "dev.praml.fixtures.boot/dev.praml.boot.BootApplication",
                              "--spring.main.web-application-type=none", "--spring.main.banner-mode=off"],
                             env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (scratch / "runtime.log").write_text(runtime.stdout)
    if runtime.returncode:
        if "ResolutionException" in runtime.stdout and "contains package org.springframework." in runtime.stdout:
            print("UNSUPPORTED selected named AOT configuration: generated framework packages overlap Spring modules. "
                  "The approved classpath AOT/native pipeline is tested separately; this is not a Baseline blocker.")
        else:
            print("ERROR Boot AOT runtime failed for an unclassified reason")
        print(runtime.stdout)
        return 1
    if "BASELINE_MODULE=dev.praml.fixtures.boot" not in runtime.stdout:
        print("ERROR Boot AOT runtime did not demonstrate the expected named application module")
        return 2
    print("PASS Boot AOT named-module runtime (not native executable certification)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
