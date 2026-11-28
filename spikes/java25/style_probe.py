"""Differential formatter fixtures and checks for rules the reformat CLI leaves untouched."""

from pathlib import Path
import re
import shutil
import xml.etree.ElementTree as ET

from probe import ROOT, copy_fixture, require


def replace_once(text, old, new):
    require(text.count(old) == 1, f"Fixture fragment must occur once: {old!r}")
    return text.replace(old, new, 1)


def margin_source(length, *, wrappable):
    line = '    void boundary(String {}, String second) {{' if wrappable else '    String value = "{}";'
    payload = "a" * (length - len(line.format("")))
    body = line.format(payload) + ("\n    }" if wrappable else "")
    return f"package dev.praml.spike;\n\nfinal class Margin {{\n{body}\n}}\n"


def write_cases(directory, cases):
    for name, source in cases.items():
        (directory / f"{name}.java").write_text(source, encoding="utf-8")


def snapshot(directory):
    return {path.relative_to(directory): path.read_bytes() for path in directory.rglob("*.java")}


def verify_style(output, build, format_java):
    layout = (ROOT / "style/Layout.java.txt").read_text(encoding="utf-8")
    work = copy_fixture(output, "style-fixture")
    source = work / "src/main/java/dev/praml/spike"
    write_cases(source, {"Layout": layout, "Margin": margin_source(140, wrappable=False),
                         "MarginParameters": margin_source(138, wrappable=True).replace("class Margin {", "class MarginParameters {")})
    canonical = snapshot(work / "src")
    for sample in range(4):
        label = "formatter-cold" if sample == 0 else f"formatter-warm-{sample}"
        format_java(label, work / "src", len(canonical), markers=(f"{len(canonical)} file(s) are well formed.",))
        require(snapshot(work / "src") == canonical, "Dry run changed a positive fixture")
    build("checkstyle-positive", work, "validate", markers=("You have 0 Checkstyle violations.",))

    fixes = {
        "Indent": ("    int simple()", "\tint simple()"),
        "Continuation": ("            String descriptiveSecondParameter,", "        String descriptiveSecondParameter,"),
        "Method": ("    int simple() {\n        return 1;\n    }", "    int simple() { return 1; }"),
        "LineBreaks": ("return 1;", "return\n                1;"),
        "IfBraces": ("if (size < 0) {\n            size = 0;\n        }", "if (size < 0) size = 0;"),
        "ForBraces": ("step++) {\n            size = max(step, size);\n        }", "step++) size = max(step, size);"),
        "EnhancedForBraces": ("List.of(1, 2)) {\n            size = max(step, size);\n        }", "List.of(1, 2)) size = max(step, size);"),
        "WhileBraces": ("while (size > 0) {\n            size = min(0, size - 1);\n        }", "while (size > 0) size = min(0, size - 1);"),
        "Parameters": ("descriptiveSecondParameter,\n            String descriptiveThirdParameter,",
                       "descriptiveSecondParameter, String descriptiveThirdParameter,"),
        "Chain": ('append("third synthetic value")\n                .append(', 'append("third synthetic value").append('),
    }
    fix_work = output / "formatter-negative"
    fix_work.mkdir()
    changed = {name: replace_once(layout, *change).replace("class Layout {", f"class {name} {{") for name, change in fixes.items()}
    java25 = (source / "Java25.java").read_text(encoding="utf-8")
    changed["Java25"] = replace_once(java25, "        super();", "  super ( );")
    changed["MarginParameters"] = margin_source(142, wrappable=True).replace("class Margin {", "class MarginParameters {")
    write_cases(fix_work, changed)
    before = snapshot(fix_work)
    format_java("formatter-negative", fix_work, len(changed), status=1,
                markers=tuple(f"{name}.java...Needs reformatting" for name in changed))
    require(snapshot(fix_work) == before, "Dry run changed a negative fixture")
    format_java("formatter-fix", fix_work, len(changed), dry=False)
    formatted = snapshot(fix_work)
    for name in fixes:
        expected = layout.replace("class Layout {", f"class {name} {{").encode()
        require(formatted[Path(f"{name}.java")] == expected, f"Unexpected formatted layout for {name}")
    require(formatted[Path("Java25.java")] == java25.encode(), "Java 25 constructor not correctly formatted")
    boundary = formatted[Path("MarginParameters.java")].decode().splitlines()
    require(all(len(line) <= 140 for line in boundary) and "            String second) {" in boundary,
            "The over-margin signature was not wrapped at continuation indentation")
    format_java("formatter-idempotent-dry", fix_work, len(changed), markers=(f"{len(changed)} file(s) are well formed.",))
    format_java("formatter-idempotent-write", fix_work, len(changed), dry=False)
    require(snapshot(fix_work) == formatted, "Second format changed files")

    gaps = {
        "ImportOrder": (layout.replace("import java.util.ArrayList;\nimport java.util.List;",
                                       "import java.util.List;\nimport java.util.ArrayList;"), "CustomImportOrderCheck"),
        "StaticOrder": (layout.replace("import static java.lang.Math.max;\nimport static java.lang.Math.min;",
                                       "import static java.lang.Math.min;\nimport static java.lang.Math.max;"), "CustomImportOrderCheck"),
        "StaticGroup": (layout.replace("import java.util.List;\n\n", "import java.util.List;\n"), "CustomImportOrderCheck"),
        "StaticLast": (layout.replace("import java.util.ArrayList;\nimport java.util.List;\n\n"
                                       "import static java.lang.Math.max;\nimport static java.lang.Math.min;",
                                       "import static java.lang.Math.max;\nimport static java.lang.Math.min;\n\n"
                                       "import java.util.ArrayList;\nimport java.util.List;"), "CustomImportOrderCheck"),
        "PackageWildcard": (layout.replace("import java.util.ArrayList;\nimport java.util.List;", "import java.util.*;"), "AvoidStarImportCheck"),
        "StaticWildcard": (layout.replace("import static java.lang.Math.max;\nimport static java.lang.Math.min;",
                                          "import static java.lang.Math.*;"), "AvoidStarImportCheck"),
        "Margin": (margin_source(141, wrappable=False), "LineLengthCheck"),
    }
    negative = copy_fixture(output, "checkstyle-negative")
    source = negative / "src/main/java/dev/praml/spike"
    write_cases(source, {name: case.replace("class Layout {", f"class {name} {{") for name, (case, _) in gaps.items()})
    format_java("formatter-imports-and-hard-margin", source, len(gaps) + 2, status=1,
                markers=("StaticGroup.java...Needs reformatting", "8 file(s) are well formed.",
                         *(f"{name}.java...Formatted well" for name in gaps if name != "StaticGroup")))
    build("checkstyle-negative", negative, "-o", "validate", status=1, markers=("Checkstyle violation",))
    report = ET.parse(negative / "target/checkstyle-result.xml").getroot()
    findings = {Path(file.get("name")).stem: {error.get("source").split(".")[-1] for error in file.findall("error")}
                for file in report.findall("file")}
    for name, (_, validator) in gaps.items():
        require(validator in findings.get(name, set()), f"Checkstyle missed {name}: {findings}")
