#!/usr/bin/env python3
"""JPMS encapsulation controls plus real packaged Spring Boot named/classpath launches."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
from zipfile import ZipFile

from java_fixture_versions import require_current_boot_archive

ROOT = Path(__file__).resolve().parents[1]


def run(command: list[str], *, expected: int = 0, marker: str = "") -> str:
    result = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode != expected or marker not in result.stdout:
        raise RuntimeError(f"exit {result.returncode}, expected {expected}; marker {marker!r}: "
                           f"{' '.join(command)}\n{result.stdout}")
    return result.stdout


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--java", type=Path, required=True)
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--maven", type=Path, required=True)
    parser.add_argument("--repository", type=Path, required=True)
    args = parser.parse_args()
    java = args.java.resolve(strict=True)
    javac = java.with_name("javac")
    work = args.work_dir.resolve()
    work.mkdir(parents=True, exist_ok=True)
    os.environ.update(JAVA_HOME=str(java.parent.parent), TMPDIR=str(work),
                      JAVA_TOOL_OPTIONS=f"-Djava.io.tmpdir={work} -XX:-UsePerfData", LC_ALL="C.UTF-8")
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="jpms-", dir=work) as scratch:
        root = Path(scratch)
        source = root / "src"
        out = root / "mods"
        module = source / "sample.mod"
        (module / "sample/api").mkdir(parents=True)
        (module / "sample/internal").mkdir(parents=True)
        (module / "module-info.java").write_text("module sample.mod { exports sample.api; }\n")
        (module / "sample/api/PublicApi.java").write_text(
            'package sample.api; public class PublicApi { private static String secret = "ok"; }\n')
        (module / "sample/internal/Hidden.java").write_text("package sample.internal; public class Hidden {}\n")
        run([str(javac), "--module-source-path", str(source), "-d", str(out),
             *map(str, sorted(module.rglob("*.java")))])
        launcher = root / "Launcher.java"
        launcher.write_text('public class Launcher { public static void main(String[] a) throws Exception { '
                            'var c = Class.forName("sample.api.PublicApi"); '
                            'if (!"sample.mod".equals(c.getModule().getName())) throw new AssertionError(); '
                            'System.out.println(c.getModule().getName()); } }\n')
        run([str(javac), "-d", str(root), str(launcher)])
        launch = [str(java), "--module-path", str(out), "--add-modules", "sample.mod", "-cp", str(root)]
        run(launch + ["Launcher"], marker="sample.mod")
        run([str(java), "-cp", str(root), "Launcher"], expected=1, marker="ClassNotFoundException")
        inaccessible = root / "Inaccessible.java"
        inaccessible.write_text('public class Inaccessible { sample.internal.Hidden value; }\n')
        run([str(javac), "-J-Duser.language=en", "--module-path", str(out), "--add-modules", "sample.mod",
             "-d", str(root), str(inaccessible)], expected=1, marker="does not export")
        reflect = root / "Reflect.java"
        reflect.write_text('public class Reflect { public static void main(String[] a) throws Exception { '
                           'Class.forName("sample.api.PublicApi").getDeclaredField("secret").setAccessible(true); } }\n')
        run([str(javac), "-d", str(root), str(reflect)])
        run(launch + ["Reflect"], expected=1, marker="InaccessibleObjectException")
        print("PASS JPMS controls: named runtime; classpath fallback, unexported API and unopened reflection rejected")

        settings = root / "settings.xml"
        settings.write_text("<settings/>\n")
        mvn = [str(args.maven.resolve(strict=True)), "-B", "-ntp", "-o", "-gs", str(settings), "-s", str(settings),
               f"-Dmaven.repo.local={args.repository.resolve()}"]
        copied = root / "generic"
        shutil.copytree(ROOT / "fixtures/generic-positive", copied, ignore=shutil.ignore_patterns("target"))
        descriptor = copied / "src/main/java/module-info.java"
        descriptor.unlink()
        # A separate no-descriptor configuration proves classpath consumers retain full business tests.
        for name in ("ModuleRuntimeTest.java", "ModuleRuntimeIT.java"):
            (copied / "src/test/java/dev/praml/fixture" / name).unlink()
        run(mvn + ["-f", str(copied / "pom.xml"), "clean", "verify"],
            marker="BUILD SUCCESS")
        shutil.copyfile(ROOT / "fixtures/generic-positive/src/main/java/module-info.java", descriptor)
        for name in ("ModuleRuntimeTest.java", "ModuleRuntimeIT.java"):
            shutil.copyfile(ROOT / "fixtures/generic-positive/src/test/java/dev/praml/fixture" / name,
                            copied / "src/test/java/dev/praml/fixture" / name)
        run(mvn + ["-f", str(copied / "pom.xml"), "-Dsurefire.useModulePath=false", "clean", "test"],
            expected=1, marker="expected: <dev.praml.fixtures.generic> but was: <null>")
        print("PASS JPMS controls: classpath configuration runs business tests; named fixture rejects forced classpath fallback")

        boot = ROOT / "fixtures/spring-boot-positive/target/spring-boot-positive-0.1.0-SNAPSHOT.jar"
        libs = root / "libs"
        libs.mkdir()
        require_current_boot_archive(boot)
        with ZipFile(boot) as archive:
            for name in archive.namelist():
                if name.startswith("BOOT-INF/lib/") and name.endswith(".jar"):
                    (libs / Path(name).name).write_bytes(archive.read(name))
        thin = root / "boot-app.jar"
        shutil.copyfile(boot.with_suffix(".jar.original"), thin)
        boot_args = ["--spring.main.web-application-type=none", "--spring.main.banner-mode=off"]
        output = run([str(java), "--module-path", f"{thin}{os.pathsep}{libs}",
                      "--add-modules", "ALL-MODULE-PATH", "--module",
                      "dev.praml.fixtures.boot/dev.praml.boot.BootApplication", *boot_args],
                     marker="BASELINE_MODULE=dev.praml.fixtures.boot")
        run([str(java), "-jar", str(boot), *boot_args], marker="BASELINE_MODULE=null")
        print("PASS Spring Boot: packaged thin JAR runs as named module; executable fat JAR is classpath fallback")
        print(output.strip())
    print(f"JPMS controls completed in {time.monotonic() - started:.2f}s")


if __name__ == "__main__":
    main()
