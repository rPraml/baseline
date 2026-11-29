#!/usr/bin/env python3
"""Test actual Boot native runtime; classpath AOT/native is an owner-approved pipeline."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile
import time
from zipfile import ZipFile

from java_fixture_versions import ROOT, boot_version, property_value, require_current_boot_archive


def native_process(command: str) -> bool:
    """Match actual builder executables/main classes, not a shell's text or our --native-image option."""
    try:
        words = shlex.split(command)
    except ValueError:
        return False
    return bool(words) and (Path(words[0]).name in {"native-image", "native-image.exe"}
                            or any(w.startswith("com.oracle.svm.hosted.NativeImageGenerator") for w in words[1:]))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("java", "maven", "repository", "work-dir", "native-image"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--mode", choices=("named", "classpath"), default="classpath")
    args = parser.parse_args()
    java = args.java.resolve(strict=True)
    # Preserve the installation's bin symlink for GRAALVM_HOME, while checking its target exists.
    native_image = args.native_image.absolute()
    native_image.resolve(strict=True)
    work = args.work_dir.resolve()
    work.mkdir(parents=True, exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix=f"boot-native-{args.mode}-", dir=work))
    project = scratch / "project"
    shutil.copytree(ROOT / "fixtures/spring-boot-positive", project, ignore=shutil.ignore_patterns("target"))
    settings = scratch / "settings.xml"
    settings.write_text("<settings/>\n")
    env = {"JAVA_HOME": str(java.parent.parent), "GRAALVM_HOME": str(native_image.parent.parent),
           "HOME": str(Path.home()), "PATH": f"{java.parent}:{native_image.parent}:/usr/bin:/bin",
           "LC_ALL": "C.UTF-8", "TZ": "UTC", "TMPDIR": str(work),
           "JAVA_TOOL_OPTIONS": f"-Djava.io.tmpdir={work} -XX:-UsePerfData"}
    processes = subprocess.run(["ps", "-eo", "pid=,args="], check=True, text=True, capture_output=True).stdout
    for line in processes.splitlines():
        pid, command = line.strip().split(None, 1)
        if int(pid) != os.getpid() and native_process(command):
            print("BLOCKED: competing Native Image build; not starting another heavy build")
            return 3
    common = [str(args.maven.resolve(strict=True)), "-B", "-ntp", "-gs", str(settings), "-s", str(settings),
              f"-Dmaven.repo.local={args.repository.resolve()}", "-f", str(project / "pom.xml")]

    def execute(command: list[str], label: str, timeout: int = 900) -> subprocess.CompletedProcess[str]:
        start = time.monotonic()
        result = subprocess.run(command, env=env, text=True, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, timeout=timeout)
        (scratch / f"{label}.log").write_text(result.stdout)
        print(f"{label}: exit={result.returncode}; {time.monotonic() - start:.2f}s; evidence={scratch}", flush=True)
        if result.returncode:
            print(result.stdout[-12000:])
        return result

    # No skip flags: demonstrate ordinary named JVM tests and coverage before the separate AOT/native diagnostic.
    if execute(common + ["clean", "verify"], "ordinary-verify").returncode:
        return 2
    aot = f"org.springframework.boot:spring-boot-maven-plugin:{boot_version()}:process-aot"
    if args.mode == "named":
        if execute(common + [aot], "aot-generation").returncode:
            return 2
        libs = scratch / "libs"
        libs.mkdir()
        boot = project / "target/spring-boot-positive-0.1.0-SNAPSHOT.jar"
        require_current_boot_archive(boot)
        with ZipFile(boot) as archive:
            for name in archive.namelist():
                if name.startswith("BOOT-INF/lib/") and name.endswith(".jar"):
                    (libs / Path(name).name).write_bytes(archive.read(name))
        temp = project / "target/native-tmp"
        temp.mkdir()
        build = execute([str(native_image), "-J-Xmx2g", "--parallelism=2", "-H:+UnlockExperimentalVMOptions",
                         f"-H:TempDirectory={temp}", "-H:-UnlockExperimentalVMOptions", "--module-path",
                         f"{project / 'target/classes'}{os.pathsep}{libs}", "--add-modules", "ALL-MODULE-PATH",
                         "--module", "dev.praml.fixtures.boot/dev.praml.boot.BootApplication",
                         "-o", str(project / "target/spring-boot-positive")], "native-build")
    else:
        plugin = property_value(project / "pom.xml", "native-build-tools.version")
        (project / "target/native-tmp").mkdir()
        build = execute(common + ["-Pbaseline-native-diagnostic", aot,
                                  f"org.graalvm.buildtools:native-maven-plugin:{plugin}:compile-no-fork"],
                        "native-build")
    if build.returncode:
        print("FAIL native build: no executable runtime evidence for the selected configuration")
        return 1
    executable = project / "target/spring-boot-positive"
    if not executable.is_file() or not os.access(executable, os.X_OK):
        print("ERROR: native build did not produce the expected executable")
        return 2
    runtime = execute([str(executable), "--spring.main.web-application-type=none", "--spring.main.banner-mode=off"],
                      "native-runtime", 90)
    print(runtime.stdout[-8000:])
    if runtime.returncode or "BASELINE_MODULE=" not in runtime.stdout:
        return 2
    negative = execute([str(executable), "--spring.main.banner-mode=not-a-mode"], "native-negative", 90)
    if negative.returncode == 0 or "banner-mode" not in negative.stdout:
        print("ERROR: native invalid-configuration negative did not fail as expected")
        return 2
    print("PASS native executable startup/context and invalid-configuration control")
    if args.mode == "named":
        if "BASELINE_MODULE=dev.praml.fixtures.boot" not in runtime.stdout:
            print("ERROR: selected named configuration did not execute in the expected named module")
            return 1
        print("PASS actual Boot native named-module runtime")
    else:
        print("PASS supported Boot classpath AOT/native runtime; no named-module claim")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
