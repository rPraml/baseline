#!/usr/bin/env python3
"""Run the round-8 style matrix against the official Qodana image (no publication)."""

import argparse
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET

from probe import ROOT, maven_runner, require, run
from style_probe import verify_style


FORMAT = ROOT / "qodana/format"
BUILD = "IU-263.8362"


def verify(output, build):
    empty = output / "empty"
    empty.mkdir()
    run(output, "formatter-empty", ["sh", str(FORMAT), "check", str(empty)], status=2,
        markers=("No Java or XML files to format.",))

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

    xml_work = output / "xml-negative"
    xml_work.mkdir()
    value = "meaningful-value-" * 12
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<project first="one" second="two"><property name="example">' + value + '</property><!--Keep this comment-->'
           '<nested><item key="value"/></nested></project>\n').encode()
    path = xml_work / "pom.xml"
    path.write_bytes(xml)
    before = ET.fromstring(xml, parser=ET.XMLParser(target=ET.TreeBuilder(insert_comments=True)))
    run(output, "formatter-xml-negative", ["sh", str(FORMAT), "check", str(xml_work)], timeout=90,
        status=1, markers=(BUILD, "pom.xml...Needs reformatting", "1 file(s) checked."))
    require(path.read_bytes() == xml, "XML dry run changed the file")
    run(output, "formatter-xml-write", ["sh", str(FORMAT), "write", str(xml_work)], timeout=90,
        markers=(BUILD, "1 file(s) formatted."))
    formatted = path.read_bytes()
    after = ET.fromstring(formatted, parser=ET.XMLParser(target=ET.TreeBuilder(insert_comments=True)))
    require(after.find("property").text == before.find("property").text == value,
            "XML formatting changed a significant long text value")
    require(after[1].tag is ET.Comment and after[1].text == "Keep this comment", "XML comment changed")
    require(after.attrib == {"first": "one", "second": "two"} and
            after.find("nested/item").attrib == {"key": "value"}, "XML attributes or structure changed")
    require(b'\n         second="two"' in formatted, "XML attributes did not wrap and align")
    require(b"\n    <property" in formatted and b"\n        <item" in formatted, "XML indentation is not four spaces")
    run(output, "formatter-xml-check", ["sh", str(FORMAT), "check", str(xml_work)], timeout=90,
        markers=("1 file(s) are well formed.",))
    run(output, "formatter-xml-idempotence", ["sh", str(FORMAT), "write", str(xml_work)], timeout=90,
        markers=("1 file(s) formatted.",))
    require(path.read_bytes() == formatted, "Second XML write changed bytes")

    mixed = output / "mixed-format"
    mixed.mkdir()
    bad_java = b"final class Mixed{int value(){return 1;}}\n"
    bad_xml = b'<project><item first="one" second="two">value</item></project>\n'
    java_file = mixed / "Mixed.java"
    xml_file = mixed / "pom.xml"
    java_file.write_bytes(bad_java)
    xml_file.write_bytes(bad_xml)
    run(output, "formatter-mixed-negative", ["sh", str(FORMAT), "check", str(mixed)], timeout=90,
        status=1, markers=("Mixed.java...Needs reformatting", "pom.xml...Needs reformatting", "2 file(s) checked."))
    require(java_file.read_bytes() == bad_java and xml_file.read_bytes() == bad_xml,
            "Mixed check modified Java or XML")
    run(output, "formatter-mixed-write", ["sh", str(FORMAT), "write", str(mixed)], timeout=90,
        markers=("2 file(s) formatted.",))
    first = (java_file.read_bytes(), xml_file.read_bytes())
    require(first[0] != bad_java and first[1] != bad_xml, "Mixed write failed to repair both formats")
    run(output, "formatter-mixed-check", ["sh", str(FORMAT), "check", str(mixed)], timeout=90,
        markers=("2 file(s) are well formed.",))
    run(output, "formatter-mixed-idempotence", ["sh", str(FORMAT), "write", str(mixed)], timeout=90,
        markers=("2 file(s) formatted.",))
    require((java_file.read_bytes(), xml_file.read_bytes()) == first, "Mixed second write changed bytes")
    print("Qodana Java/XML formatter and Checkstyle experiment assertions passed (not release clearance).")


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
