#!/usr/bin/env python3
"""Standalone real-compiler controls; requires JAVA_HOME JDK 25 and Maven dependencies."""
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT / "baseline-nullness"
JAR = MODULE / "target/baseline-nullness-0.1.0-SNAPSHOT.jar"
JSPECIFY = Path.home() / ".m2/repository/org/jspecify/jspecify/1.0.0/jspecify-1.0.0.jar"
PROCESSOR = "dev.praml.baseline.nullness.NullMarkedProcessor"


def run(command, cwd, ok, expected=None):
    result = subprocess.run(command, cwd=cwd, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if (result.returncode == 0) != ok or (expected and expected not in result.stdout):
        raise RuntimeError(f"Unexpected result: {command}\n{result.stdout}")


run([str(ROOT / "mvnw"), "-q", "-f", str(MODULE / "pom.xml"), "package"], ROOT, True)
if not JSPECIFY.is_file():
    raise RuntimeError("Resolve org.jspecify:jspecify:1.0.0 in the local Maven repository first")

cases = [
    ("package marked", {"package-info.java": "@org.jspecify.annotations.NullMarked package p;", "A.java": "package p; class A { class B {} void m() { class Local {} } }"}, True, None),
    ("class marked", {"A.java": "package p; @org.jspecify.annotations.NullMarked class A { class B {} }"}, True, None),
    ("method marked local", {"A.java": "package p; @org.jspecify.annotations.NullMarked class A { @org.jspecify.annotations.NullMarked void m() { class Local {} } }"}, True, None),
    ("missing package", {"A.java": "package p; class A {}"}, False, "not covered by JSpecify @NullMarked"),
    ("mixed classes", {"A.java": "package p; @org.jspecify.annotations.NullMarked class A {} class B {}"}, False, "not covered by JSpecify @NullMarked"),
    ("fake annotation", {"A.java": "package p; @interface NullMarked {} @NullMarked class A {}"}, False, "not covered by JSpecify @NullMarked"),
    ("package unmarked", {"package-info.java": "@org.jspecify.annotations.NullUnmarked package p;", "A.java": "package p; @org.jspecify.annotations.NullMarked class A {}"}, False, "@NullUnmarked is forbidden"),
    ("class unmarked", {"package-info.java": "@org.jspecify.annotations.NullMarked package p;", "A.java": "package p; @org.jspecify.annotations.NullUnmarked class A {}"}, False, "@NullUnmarked is forbidden"),
    ("nested unmarked", {"A.java": "package p; @org.jspecify.annotations.NullMarked class A { @org.jspecify.annotations.NullUnmarked class B {} }"}, False, "@NullUnmarked is forbidden"),
    ("method unmarked", {"A.java": "package p; @org.jspecify.annotations.NullMarked class A { @org.jspecify.annotations.NullUnmarked void m() {} }"}, False, "@NullUnmarked is forbidden"),
    ("constructor unmarked", {"A.java": "package p; @org.jspecify.annotations.NullMarked class A { @org.jspecify.annotations.NullUnmarked A() {} }"}, False, "@NullUnmarked is forbidden"),
    ("local unmarked", {"A.java": "package p; @org.jspecify.annotations.NullMarked class A { void m() { @org.jspecify.annotations.NullUnmarked class Local {} } }"}, False, "@NullUnmarked is forbidden"),
    ("package-info only", {"package-info.java": "@org.jspecify.annotations.NullUnmarked package p;"}, False, "@NullUnmarked is forbidden"),
]
with tempfile.TemporaryDirectory(prefix="baseline-nullness-") as temp:
    base = Path(temp)
    for i, (name, sources, ok, message) in enumerate(cases):
        work = base / str(i)
        work.mkdir()
        for filename, source in sources.items():
            (work / filename).write_text(source, encoding="utf-8")
        command = [str(Path(os.environ["JAVA_HOME"]) / "bin/javac"), "-cp", str(JSPECIFY), "-processorpath", str(JAR), "-processor", PROCESSOR, "-d", str(work)]
        run(command + [str(work / f) for f in sources], work, ok, message)
        print("PASS", name)
    # A cooperating processor emits production sources in a later processing round.
    generator = base / "generator"
    generator.mkdir()
    (generator / "Generator.java").write_text('''import java.util.Set;
import javax.annotation.processing.*;
import javax.lang.model.SourceVersion;
import javax.lang.model.element.TypeElement;
@SupportedAnnotationTypes("*")
public class Generator extends AbstractProcessor {
  boolean generated;
  public SourceVersion getSupportedSourceVersion() { return SourceVersion.latestSupported(); }
  public boolean process(Set<? extends TypeElement> a, RoundEnvironment r) {
    if (!generated) { generated = true; try (var w = processingEnv.getFiler().createSourceFile("p.Generated").openWriter()) {
      w.write("package p; class Generated {}");
    } catch (java.io.IOException e) { throw new RuntimeException(e); } }
    return false;
  }
}''', encoding="utf-8")
    javac = str(Path(os.environ["JAVA_HOME"]) / "bin/javac")
    run([javac, "-d", str(generator), str(generator / "Generator.java")], generator, True)
    original = generator / "A.java"
    original.write_text("package p; @org.jspecify.annotations.NullMarked class A {}", encoding="utf-8")
    run([javac, "-cp", str(JSPECIFY), "-processorpath", str(JAR) + os.pathsep + str(generator),
         "-processor", PROCESSOR + ",Generator", "-d", str(generator), str(original)], generator, False,
        "not covered by JSpecify @NullMarked")
    print("PASS generated unmarked source")
    # An actual Maven compiler execution, not merely a direct javac invocation.
    work = base / "maven"
    src = work / "src/main/java/p"
    src.mkdir(parents=True)
    (work / "pom.xml").write_text(f'''<project xmlns="http://maven.apache.org/POM/4.0.0"><modelVersion>4.0.0</modelVersion>
<groupId>test</groupId><artifactId>fixture</artifactId><version>1</version>
<dependencies><dependency><groupId>org.jspecify</groupId><artifactId>jspecify</artifactId><version>1.0.0</version></dependency></dependencies>
<build><plugins><plugin><groupId>org.apache.maven.plugins</groupId><artifactId>maven-compiler-plugin</artifactId><version>3.14.1</version>
<configuration><release>25</release><compilerArgs><arg>-processorpath</arg><arg>{JAR}</arg><arg>-processor</arg><arg>{PROCESSOR}</arg></compilerArgs></configuration>
</plugin></plugins></build></project>''', encoding="utf-8")
    java = src / "A.java"
    java.write_text("package p; class A {}", encoding="utf-8")
    command = [str(ROOT / "mvnw"), "-q", "clean", "compile"]
    run(command, work, False, "not covered by JSpecify @NullMarked")
    java.write_text("package p; @org.jspecify.annotations.NullMarked class A {}", encoding="utf-8")
    run(command, work, True)
    java.write_text("package p; @org.jspecify.annotations.NullMarked class A { @org.jspecify.annotations.NullUnmarked void m() {} }", encoding="utf-8")
    run(command, work, False, "@NullUnmarked is forbidden")
    print("PASS Maven clean compile negative/positive/negative")
