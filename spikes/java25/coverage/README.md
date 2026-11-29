# Round 9 spike: independent changed Java line coverage

> Historical evidence. [Current standards](../../../STANDARDS.md) supersede these policies and commands. The previous implementation is available at [the pre-#24 revision](https://github.com/rPraml/baseline/tree/fcacba0f0082134c1473f9a99ad767f52e23ee21).

This spike validates a **90% changed executable-line** check independent of SonarQube. It does not wire a CI gate, change the fixture or replace the existing **80% overall line and branch** checks. **95% security-critical line coverage remains a separate requirement**; identifying that scope and enforcing its coverage are not implemented here.

## Run

Use local Git and Python 3.12+ (tested with Git 2.47.3 and Python 3.13.5). No Python packages or network are required. From the repository root:

```sh
python3 -B spikes/java25/coverage/changed_coverage.py \
  --repo "$CHECKOUT" --base "$TARGET_SHA" --head "$TESTED_SHA" \
  --source-root src/main/java --report "$JACOCO_XML" \
  --report-head "$BUILD_RECORDED_SHA" --report-sha256 "$BUILD_RECORDED_XML_SHA256"
```

Set `--source-root` relative to the Git repository, not the Maven module (e.g. `module/src/main/java`). Invoke the check only after a successful clean build and required JaCoCo report generation. `0` means **PASS** or explicitly **N/A** (zero changed executable lines, not 100% coverage); `1` means coverage shortfall; `2` means invalid or insufficient inputs, not a result. A valid report and matching build evidence are required even for N/A. The output shows resolved base/head/merge-base, per-source counts, and the total.

## What is counted

- Resolve base and head once. Require non-shallow local history and exactly one Git merge base. Diff **merge-base → tested head**, not target-tip → head, index → worktree, or a hypothetical merge result. Unrelated history, ambiguous bases and unavailable objects fail rather than falling back. For merge-queue builds, check the exact integration commit if that is what was built. Supply immutable ref IDs in CI; do not let the PR choose the target/base.
- Use added/replacement **head-side** lines from zero-context Git hunks. Count new files in full. Pure deletions, old sides of replacements, mode-only changes and unchanged renames within scope do not add lines. Git detects renames at 50% similarity; an edited in-scope rename compares old and new blobs. Moves into scope from outside count the entire destination; moves out do not count. An undetected rename is a delete/add, and copies are additions. Heavy rename sweeps that hit Git's limit and warn are errors.
- Include only committed `.java` under **one** configured production source root. Match the root-relative path to JaCoCo's `package/sourcefile`, never to a basename alone. For changed candidates, check same-basename Git peers for conventional Java package paths; duplicate XML sources, unmapped changed files, out-of-range rows, incoherent source counters and detected classes without line metadata are errors. The simple package-header check deliberately rejects ambiguous forms (e.g. Java Unicode escapes, package annotations and leading annotations in the default package). Source text must be UTF-8 with LF or CRLF; new symlinks and Git submodules under the root are not supported.
- The denominator is the number of changed head lines with JaCoCo `mi + ci > 0`. The numerator is the subset with `ci > 0`. A partially covered line counts as covered, as in JaCoCo's line metric; coverage of all branches is not implied. Changed lines without instructions in a mapped source are excluded, including comments, whitespace, and any code filtered by JaCoCo. A changed file with no matching source record is **not** assumed non-executable, even if it looks like one (e.g. an unreported `package-info.java`). Counts are weighted by line across files, with an exact integer threshold, not an average of per-file percentages or a rounded comparison.

## Trust and deployment limits

JaCoCo XML has **no Git commit, source-content hash, or guarantee of build completeness**. Line bounds, consistency checks and package matching catch some mistakes, not an intact stale report with coincidentally matching paths and line numbers. The checker compares the report bytes to a SHA-256 and the evaluated head to a full commit ID **recorded by the build**. This detects a mismatched report or head if that evidence is trusted; it is not attestation. Hashing whatever XML happens to exist and labeling it with the requested head at check time proves nothing. Even the same head can yield different results with different profiles, dependencies, test selection, instrumentation, generated sources or build inputs.

For adoption, a protected workflow must obtain the target SHA, build the exact tested checkout in a fresh output directory with approved configuration, require the relevant tests/report to succeed, and bind the head and report digest when publishing the artifact (authenticate that association across jobs). Protect the checker, source roots, instrumentation scope and build evidence from PR-controlled substitution; don't give PR builds privileged credentials. This implementation accepts one flat JaCoCo module report for a single committed source root. It cannot untangle same-key classes merged from extra roots, generated sources or other modules, or prove that the build compiled/instrumented all expected code. Aggregate/multi-module reports, nonstandard source layouts and production trust enforcement are not validated here.

The checker uses read-only Git queries and blob diffs without external diffs, textconv, Git replacements, grafts or network fetching. It expects a normal locally managed repository and Git executable, not attacker-supplied `.git` metadata. XML parsing never loads external DTDs; it accepts JaCoCo's standard declaration or none and rejects internal subsets. Reports are limited to 16 MiB, and individual Git calls time out after 30 seconds. Large repositories have not been benchmarked.

## Reproduction and observed results

```sh
python3 -B -m unittest discover -s spikes/java25/coverage -v
# Set tool_dir to the directory containing the two verified, unpacked archives.
# Set build_output to the successful `probe.py build` output from ../README.md (e.g. "$tool_dir/build").
python3 -B spikes/java25/coverage/fixture_probe.py "$(mktemp -d "$HOME/baseline-coverage.XXXXXXXX")/run" \
  --cache "$tool_dir" --baseline-build "$build_output"
```

The fixture probe uses Azul Java **25.0.5.1**, Maven **4.0.0-rc-7**, JaCoCo **0.8.16**, and a scratch copy of the supplied build's dependency cache. Defaults when omitted are `~/.cache/baseline-spike` for tools and its `review-build/` for the earlier build output. It uses Maven offline, empty settings, and the round 9 fixture default (`-Xlint:all,-processing` and `-Werror`); no additional compiler or coverage overrides are used. It creates synthetic commit objects in a scratch repository (no branch commits), exports the precise trees, and saves logs/reports in the supplied directory. Maven's `target/` and `.mvn/target/` are build outputs; the probe checks the other exported files are unchanged. The old `fixture-warm` (8/8) and `weak-tests` (1/8) reports were checked for parser compatibility only, not repurposed as evidence for the new heads.

Both new builds edit the existing `size()` return and add a `doubledSize()` return. The positive variant adds a test assertion exercising the new method. The negative variant leaves it untested while retaining the original tests. Both run `clean verify`, pass all three tests and meet the existing overall JaCoCo line/branch checks. This isolates the changed-line failure from a generic build or overall coverage failure.

| Case | Maven wall time / exit | Overall lines | Changed lines | Checker wall time / exit |
| --- | ---: | ---: | ---: | ---: |
| Positive | 21.149 s / 0 | 9/9 | 2/2 (100%; 3 non-executable excluded) | 0.114 s / 0 |
| Negative | 42.973 s / 0 | 8/9 | 1/2 (50%; 3 non-executable excluded) | 0.116 s / 1 |
| Inlined constant control | 13.607 s / 0 | 9/9 | N/A (1 non-executable excluded) | 0.114 s / 0 |
| Replay positive XML and evidence against negative head | — | — | rejected before scoring | 0.064 s / 2 |

The separate inlined-constant control edits only `private static final int CEILING = 10` to `9`. `javap`
confirms `bipush 9` at the unchanged constructor site; behavior can change for values ≥10. JaCoCo has no
instruction row on the declaration: the changed-line measurement is **N/A**, not green or 100%. Before required
adoption, add a protected companion hold/review for semantic changes with no associated executable line (e.g.
constants, annotations, generated code), including when mixed with covered executable lines. Do not convert
an ambiguous no-denominator result into a passed change gate. This prototype does not automate that semantic check.

These are single local wall-clock measurements with cached dependencies, not cold-run or CI timings. The 17 edge tests ran in about 2.0 s; they cover exact threshold and rounding, partial lines, non-executable and delete-only changes, renamed and moved files, scoped paths and literal Git path parsing, missing and ambiguous inputs, unsafe XML declarations, and divergent, shallow, unrelated and criss-cross Git histories. CI runner cost and review effort were not measured.
