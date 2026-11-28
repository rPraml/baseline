#!/usr/bin/env python3
"""Run the round-8 style matrix against the official Qodana image (no publication)."""

import argparse
from pathlib import Path
import shutil

from probe import ROOT, maven_runner, require, run
from style_probe import verify_style


FORMAT = ROOT / "qodana/format"
BUILD = "IU-263.8362"


def verify(output, build):
    empty = output / "empty"
    empty.mkdir()
    run(output, "formatter-empty", ["sh", str(FORMAT), "check", str(empty)], status=2,
        markers=("No Java files to format.",))

    sibling = output / "ambiguous"
    target = output / "ambiguous\n"
    sample = b"class Guard{int answer(){return 42;}}\n"
    for directory in (sibling, target):
        directory.mkdir()
        (directory / "Guard.java").write_bytes(sample)
    run(output, "formatter-unsafe-mount-path", ["sh", str(FORMAT), "write", str(target)], status=2,
        markers=("Usage: format",))
    require(all((directory / "Guard.java").read_bytes() == sample for directory in (sibling, target)),
            "rejected mount path changed files")

    def format_java(label, work, count, *, dry=True, status=0, markers=()):
        return run(output, label, ["sh", str(FORMAT), "check" if dry else "write", str(work)], timeout=90,
                   status=status, markers=(BUILD, f"{count} file(s) {'checked' if dry else 'formatted'}.", *markers))

    verify_style(output, build, format_java)
    print("Qodana formatter and Checkstyle experiment assertions passed (not release clearance).")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new private scratch directory outside the repository")
    parser.add_argument("--java-home", required=True, type=Path)
    parser.add_argument("--maven-home", required=True, type=Path)
    parser.add_argument("--baseline-build", required=True, type=Path, help="successful probe.py build output")
    args = parser.parse_args()
    output = args.output.resolve()
    require(not output.is_relative_to(ROOT.parents[1]), "use a scratch directory outside the repository")
    output.mkdir(mode=0o700)
    shutil.copytree(args.baseline_build.resolve() / "repository", output / "repository")
    maven = maven_runner(output, args.maven_home.resolve(), args.java_home.resolve())
    verify(output, lambda label, work, *goals, **kwargs: maven(label, work, "-o", *goals, **kwargs))


if __name__ == "__main__":
    main()
