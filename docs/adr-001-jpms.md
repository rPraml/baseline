# ADR 001: named modules for new Java projects

**Status:** accepted policy (owner decision #19); candidate implementation has unresolved compatibility blockers.

## Context

A descriptor on disk does not prove named-module runtime. Earlier parents forced tests onto the classpath, and Boot's
executable fat JAR also uses classpath loading. Strong boundaries must be demonstrated without weakening analysis,
coverage, mutation, native-runtime or security gates. Existing projects must not be forced to migrate.

## Decision

All new Java libraries and executable applications, including Spring Boot, use explicit JPMS descriptors and actual
named-module execution where technically feasible. Choose stable names, avoid split packages, export narrow APIs and
qualify only demonstrated reflective opens. Use standard Maven module-path detection and descriptor enforcement;
assert production module identity and test rejected classpath fallback/encapsulation violations.

Existing-project staged adoption is permitted without forced migration. A new-project exception needs a demonstrated
technical blocker, documented scope and owner approval. Automatic third-party modules are permitted after validation;
warning handling must be local and justified, not a global lint reduction.

## Consequences and alternatives

- The candidate parent uses standard Enforcer file checks for conventional source roots; custom source layouts need
  equivalent enforcement. Merely adding an automatic module name to a library is not an explicit descriptor.
- Boot's tested thin-JAR module launch is viable for JVM applications; its convenient `java -jar` form does not satisfy
  named-runtime policy. This avoids a blanket Spring exception.
- PIT's classpath minion and Boot AOT's generated split framework packages are demonstrated limitations of the tested
  versions. Earlier classpath mutation/AOT/native exception requests are **deferred pending current stable-release retests**, not approved; gates remain blocked pending an
  owner decision or supported solution. Minimal GraalVM named-module native runtime succeeds, but does not certify Boot.
- Ebean enhancement, query beans, reflective entity access and native behavior must be coordinated with #14 Phase 2.
- Keeping classpath defaults for all new projects would avoid integration work but conflicts with the owner decision.
  Broad opens, relocated framework packages and custom Maven plugins are not adopted as speculative workarounds.

See [canonical Java policy](../profiles/java.md), [compatibility findings](jpms-boot-native.md) and
[verification/accounting](implementation-report-17-20.md). #9/#12 rollout blockers and human merge/release approval remain.
