# Experimental multi-module changed coverage (#10)

`scripts/coverage_multi.py` reuses the [single-root spike](../spikes/java25/coverage/README.md) and combines changed executable lines across explicitly listed, non-overlapping roots, weighted by line count. It is an experiment, **not a trusted or complete gate**. It does not change Maven gates or workflows. Run with Python 3.12+ and Git:

```sh
python3 scripts/coverage_multi.py --repo /path/to/repo --base BASE_SHA --head HEAD_SHA --manifest /path/to/modules.json
```

The JSON manifest is a nonempty array, with one entry per production root:

```json
[{"source_root":"module/src/main/java","report":"/absolute/path/jacoco.xml","report_head":"full-build-commit-oid","report_sha256":"lowercase-report-sha256"}]
```

Each report must be a flat per-module JaCoCo XML report for exactly that root. Exit codes: 0 = measured PASS, 1 = FAIL, 2 = ERROR, 3 = N/A requiring review. A measured PASS is not approval: non-executable changes can include semantic changes such as inlined constants, including when mixed with covered lines. A protected companion review/hold is still necessary. Empty modules, deletions, resources, generated sources, unusual layouts, and source/report attribution require explicit policy; do not omit modules merely to obtain a pass.

## Blockers before adoption

- The manifest, complete module inventory, root selection, target commit and checker must come from protected configuration, not the change under test. This tool cannot prove inventory completeness or detect a deliberately omitted module.
- The supplied head and digest are assertions, not provenance. Even a correctly hashed stale or fabricated report labeled with the current head can pass. A trusted clean build must authenticate and bind the exact commit, build inputs, test execution, instrumentation and all report bytes. JaCoCo's missing/stale data and skipped tests can fail open in local builds; see [parent investigation](maven-parents.md). No trusted build integration is implemented here.
- Same-key sources from extra roots or generated sources can be merged in a report without detection. Build configuration, coverage exclusions, module applicability and the 90% aggregation scope need owner-reviewed enforcement. This experiment uses repository-wide line weighting, not per-module thresholds.
- Security-critical classification and >=95% line coverage are not defined or enforced. Owner-controlled scope and treatment of empty/missing reports are prerequisites. Overall 80% line/branch checks remain separate.
- N/A is distinct from PASS, but the semantic review of non-executable changed lines is not automated. No production CI or consumer changes were made; #3's wider security and workflow requirements remain open.
