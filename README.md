# Baseline

Versioned engineering policies and reusable quality configurations for software projects. Maven is the default for Java backends; Gradle is appropriate for Android and justified exceptions.

Status: initial policy drafting. No released standard or validated shared build configuration yet.

See [standards](STANDARDS.md) and [Java profile](profiles/java.md).

Planned Maven coordinates: `dev.praml:baseline-parent` and `dev.praml:baseline-spring-boot-parent`. Additional configuration artifacts such as `baseline-checkstyle` and `baseline-spotbugs` may be introduced if needed. Never store project secrets here.
