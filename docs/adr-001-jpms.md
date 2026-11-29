# ADR 001: JPMS adoption policy

> Historical evidence. [Current standards](../STANDARDS.md) supersede these policies and commands. The previous implementation is available at [the pre-#24 revision](https://github.com/rPraml/baseline/tree/fcacba0f0082134c1473f9a99ad767f52e23ee21).

**Status:** Accepted owner revision #19 (2026-11-29), superseding the earlier mandatory policy: JPMS is optional for applications and recommended, not mandatory, for libraries.

Earlier policy required explicit descriptors and named-module runtime for new Java projects. That requirement is withdrawn. Preserve named-module tests for supported configurations, but do not reject approved classpath configurations. Where JPMS is used, prefer stable module names, narrow exports and qualified opens justified by demonstrated reflection needs.

PIT classpath execution is permitted; retain the >=75% mutation score with meaningful business tests. Classpath AOT/native pipelines are permitted; claims of native support require actual executable-runtime and negative tests. Ebean #14 is an independent optional experiment, not a Baseline 1.0 or PR #21 blocker.

Compatibility findings and historical evidence remain in [JPMS findings](jpms-boot-native.md) and [implementation report](implementation-report-17-20.md); those findings describe tested configurations, not unconditional policy blockers. Formatter #9 is a separate follow-up, not a release blocker. #11 Central USER_MANAGED validation/signatures/build-once promotion and #12 protected main, native required checks and independent AI review followed by explicit owner review and merge remain release prerequisites. No consumer or protection changes are authorized here.
