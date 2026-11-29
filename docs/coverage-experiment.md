# Coverage scope and trusted automated N/A

> Historical evidence. [Current standards](../STANDARDS.md) supersede these policies and commands. The previous implementation is available at [the pre-#24 revision](https://github.com/rPraml/baseline/tree/fcacba0f0082134c1473f9a99ad767f52e23ee21).

Current owner policy (#10/#12, 2026-11-29) allows changed-coverage N/A for demonstrably non-executable changes without
separate per-case human approval. Numeric thresholds remain **80% overall line/branch, 90% changed executable lines,
95% security-critical lines**. N/A is not 100% coverage. Missing, stale or ambiguous evidence and uncovered executable
changes remain blocking.

`scripts/ci_java.py` is the current conventional-reactor runner. It binds exact Git commit/build inputs, validates the
protected module/test applicability inventory, runs a fresh isolated clean build, checks test results and JaCoCo sessions,
then compares Maven's report against an independent regeneration from compiled classes and execution data. That complete
chain—not a filename guess or a project-authored N/A declaration—supports automatic non-executable classification.
Mapped non-instruction lines (including declarations/constants with no instructions) are excluded from the executable
denominator. Root `module-info.java` is non-executable by construction; fabricated executable rows or nested ambiguous
descriptors fail. Missing ordinary Java source records are never assumed non-executable.

Mixed changes pass only if their executable denominator meets 90%; non-executable lines are reported separately. A
purely non-executable change is reported N/A and accepted only after all other applicable gates pass. Actual Java
scope deletion and removal-only hunks cannot be classified from head-only bytecode evidence and currently fail
conservatively. Same-commit main/nightly runs have no changed comparison; overall/critical coverage still applies.

POM and resource-only modules require explicit applicability and verification that no Java classes/tests were hidden.
Applicable Java modules must have the required test reports, execution data, compiled class inventory and executable
coverage. Report skips, stale data, disabled agents, missing mappings and unexpected modules/classes fail closed.

`scripts/coverage_multi.py` and `spikes/java25/coverage/changed_coverage.py` remain historical standalone measurement
utilities. Caller-supplied report/head/digest fields do not by themselves establish trusted freshness or provenance;
do not use those tools instead of the current CI evidence chain. Their measurement tests and historical timings remain
useful, but a standalone N/A is not adoption or release approval. #12 still requires protected enforcement and independent
human merge approval; #11 remains a separate release prerequisite.
