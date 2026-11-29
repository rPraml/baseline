#!/usr/bin/env python3
"""Ablate javac JPMS options in the Java 25 spike without touching the source fixture."""
from __future__ import annotations
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import time
import xml.etree.ElementTree as ET

OPTIONS = [
    "-J--add-exports=jdk.compiler/com.sun.tools.javac.api=ALL-UNNAMED",
    "-J--add-exports=jdk.compiler/com.sun.tools.javac.file=ALL-UNNAMED",
    "-J--add-exports=jdk.compiler/com.sun.tools.javac.main=ALL-UNNAMED",
    "-J--add-exports=jdk.compiler/com.sun.tools.javac.model=ALL-UNNAMED",
    "-J--add-exports=jdk.compiler/com.sun.tools.javac.parser=ALL-UNNAMED",
    "-J--add-exports=jdk.compiler/com.sun.tools.javac.processing=ALL-UNNAMED",
    "-J--add-exports=jdk.compiler/com.sun.tools.javac.tree=ALL-UNNAMED",
    "-J--add-exports=jdk.compiler/com.sun.tools.javac.util=ALL-UNNAMED",
    "-J--add-exports=jdk.compiler/com.sun.tools.javac.code=ALL-UNNAMED",
    "-J--add-exports=jdk.compiler/com.sun.tools.javac.comp=ALL-UNNAMED",
    "-J--add-opens=jdk.compiler/com.sun.tools.javac.code=ALL-UNNAMED",
    "-J--add-opens=jdk.compiler/com.sun.tools.javac.comp=ALL-UNNAMED",
]

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="new or empty scratch directory")
    parser.add_argument("--fixture", type=Path, default=Path("spikes/java25/fixture"))
    parser.add_argument("--maven", default="mvn")
    parser.add_argument("--repo", type=Path, help="optional shared/local Maven repository")
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    out = args.output.resolve()
    if out.exists() and any(out.iterdir()):
        parser.error(f"output directory must be empty: {out}")
    out.mkdir(parents=True, exist_ok=True)
    fixture = args.fixture.resolve()
    ns = {"m": "http://maven.apache.org/POM/4.0.0"}
    results = []
    for index, removed in enumerate([None, *OPTIONS]):
        case = out / f"case-{index:02d}"
        shutil.copytree(fixture, case, ignore=shutil.ignore_patterns("target", ".git"))
        pom = case / "pom.xml"
        tree = ET.parse(pom)
        # Reconstruct the original twelve-option configuration in scratch, not in the shared defaults.
        compiler_args = tree.find(".//m:compilerArgs", ns)
        if compiler_args is None:
            raise RuntimeError("fixture has no compilerArgs")
        for node in list(compiler_args):
            if (node.text or "").strip().startswith(("-J--add-exports=", "-J--add-opens=")):
                compiler_args.remove(node)
        for option in OPTIONS:
            if option != removed:
                ET.SubElement(compiler_args, "{http://maven.apache.org/POM/4.0.0}arg").text = option
        tree.write(pom, encoding="UTF-8", xml_declaration=True)
        settings = case / "settings.xml"
        settings.write_text("<settings/>\n")
        command = [args.maven, "-B", "-ntp", "-gs", str(settings), "-s", str(settings),
                   "-f", str(pom), "-Djava.io.tmpdir=" + str(out)]
        if args.repo:
            command.append("-Dmaven.repo.local=" + str(args.repo.resolve()))
        if args.offline:
            command.append("-o")
        command.append("compile")
        env = os.environ.copy()
        env["TMPDIR"] = str(out)
        env["JAVA_TOOL_OPTIONS"] = f"-Djava.io.tmpdir={out} -XX:-UsePerfData"
        started = time.monotonic()
        proc = subprocess.run(command, cwd=case, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        elapsed = time.monotonic() - started
        (case / "maven.log").write_text(proc.stdout)
        result = "PASS" if proc.returncode == 0 else "FAIL"
        print(f"{index:02d} {result} {elapsed:.2f}s without {removed}")
        results.append((removed or "original baseline", result, elapsed, proc.returncode))
        if removed is None and proc.returncode:
            raise RuntimeError(f"Original baseline did not compile: {case / 'maven.log'}")
    (out / "results.tsv").write_text("option\tresult\tseconds\texit\n" + "".join(f"{o}\t{r}\t{t:.2f}\t{c}\n" for o,r,t,c in results))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
