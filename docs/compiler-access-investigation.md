# Compiler JVM access: #18

Java 25.0.5.1, Maven 4.0.0-rc-7, Compiler Plugin 3.16.0, Error Prone 2.53.0, NullAway 0.14.4, Lombok 1.18.48.
All options below configure **forked javac's tool JVM** (`-J`), not application-module readability or reflective access.
The processors/plugin load on the processor path as unnamed compiler tools, so `ALL-UNNAMED` is the appropriate target.
No corresponding flags are added to Surefire, Failsafe or application launches.

## Individual investigation

The original twelve-option configuration was compiled, then each option was removed individually in scratch copies
of the Java compatibility spike. Seven omissions failed; five passed. Independent removals can overlap in effect:
`--add-opens` also permits public access, so an export can appear unnecessary while an open of the same package remains.
A passing small-source ablation does **not** prove an unexecuted compiler-tool path safe.

| Package in `jdk.compiler` | Original option | Sole omission | Final decision / requiring code |
| --- | --- | --- | --- |
| `com.sun.tools.javac.api` | exports | fail | Retain: Error Prone `BaseErrorProneJavaCompiler` task/listener integration. |
| `com.sun.tools.javac.file` | exports | pass | Retain: `jdeps -verbose:class` on `error_prone_check_api` shows `MaskedClassLoader$MaskedFileManager -> JavacFileManager`; lazy loading means the small fixture does not exercise this path. |
| `com.sun.tools.javac.main` | exports | fail | Retain: Error Prone compiler integration with `Main`/`JavaCompiler`. |
| `com.sun.tools.javac.model` | exports | fail | Retain: explicit access error, Error Prone `ASTHelpersSuggestions -> JavacElements`. |
| `com.sun.tools.javac.parser` | exports | fail | Retain: explicit access error, Error Prone `ASTHelpers -> JavaTokenizer`. |
| `com.sun.tools.javac.processing` | exports | fail | Retain: explicit access error, Error Prone `ErrorPronePlugins -> JavacProcessingEnvironment`. |
| `com.sun.tools.javac.tree` | exports | fail | Retain: Error Prone/NullAway `JCTree` analysis; plugin initialization fails without access. |
| `com.sun.tools.javac.util` | exports | fail | Retain: Error Prone/NullAway compiler `Context`, `Names` and collections; analyzer initialization fails without access. |
| `com.sun.tools.javac.code` | exports | pass | Retain **instead of the open**: Error Prone/NullAway direct `Symbol`/`Type` access is visible in bytecode. Original open masked this export's necessity. |
| `com.sun.tools.javac.comp` | exports | pass | **Remove**: redundant with the retained open of the same package. |
| `com.sun.tools.javac.code` | opens | pass | **Remove**: no demonstrated deep-reflection need in the configured tools; retain narrower export. |
| `com.sun.tools.javac.comp` | opens | pass | Retain: Error Prone `FindIdentifiers.findIdent` calls `Resolve.getDeclaredMethod("findIdent", ...)` and `setAccessible(true)`; `Refaster Template` also reflects into `AttrContext`/`Resolve`. Simple fixtures miss these lazy paths. |

Each remaining option is documented immediately alongside its argument in both the parent and maintained spike POM.
The final configuration removes two options, not the five suggested by naively interpreting single omissions.
Error Prone's source artifacts from public Maven Central and `jdeps` corroborate the lazy-path findings. The normal
Maven errors for api/main/tree/util did not identify a precise denied class; do not misrepresent those as isolated
class-level error evidence.

## Positive and negative controls

- Twelve original single-option ablations: 69.5 s total (4.8–6.4 s each), plus an original baseline compile.
- Error Prone `ReferenceEquality` and marked NullAway nullable-return negatives rejected, 6.3 s combined.
- Direct modular `javac` with Lombok and the custom marker processor, **without Error Prone/NullAway or any compiler
  exports/opens**, compiled successfully with `--release 25 -Xlint:all,-processing -Werror`. Lombok emitted its upstream
  Unsafe runtime notice; it did not need these externally supplied compiler-access flags. This is not a future-JDK guarantee.
- Final parent configuration passes ordinary and timestamped clean installs, named-module unit/integration tests,
  Lombok getter/custom generated API checks, and the existing lint/processor/NullAway/coverage negatives. See the
  [coordinated verification record](implementation-report-17-20.md). The actual PIT named-runtime blocker is separate.

Revalidate on every JDK or compiler-tool upgrade. Do not remove a lazy-path option solely because a small source
compiles, and do not add blanket access for a hypothetical processor.

## Repeat the original ablations

```sh
export JAVA_HOME=/path/to/jdk25
export PATH="$JAVA_HOME/bin:$PATH"
python3 scripts/probe-compiler-access.py \
  --output /path/to/new-empty-scratch --maven /path/to/maven4/bin/mvn \
  --repo /path/to/local-maven-cache --offline
```

The script reconstructs the **original twelve flags only in scratch**, includes a baseline control, and writes every
Maven log plus `results.tsv`. It is an investigation, not a quality-gate pass inferred from expected compilation errors.
Normal parent fixture builds validate the reduced configuration with all quality gates still enabled.
