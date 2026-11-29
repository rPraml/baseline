# Contributing

This repository defines reusable Baseline build defaults. Start with [STANDARDS.md](STANDARDS.md), the relevant
[profiles](profiles/), [Definition of Done](DEFINITION_OF_DONE.md) and the linked issue. Keep changes scoped and
include a passing positive consumer plus a negative control for each gate being changed. Never convert an unavailable,
failed, advisory, or not-yet-cleared check into a pass.

## Local build

Install JDK 25. `./mvnw` bootstraps Maven 4.0.0-rc-7 from Maven Central and verifies the pinned SHA-512 before use.
The first build requires public Maven Central access and disk space for Spring Boot and analysis dependencies.

```sh
./mvnw --version
./mvnw clean install
python3 -B scripts/verify-fixtures.py --maven ./mvnw --java "$JAVA_HOME/bin/java" \
  --repository "$HOME/.cache/baseline-parents-m2"
```

`clean install` builds and installs only into the local Maven repository. The fixture verifier uses a private scratch
repository and temporary consumer copies; it never deploys or contacts a publishing endpoint. A positive result does
not clear production rollout. See [the parent implementation report](docs/maven-parents.md) for gate status and
unresolved requirements.

## Changes

- Keep Maven model 4.0.0 for published consumers; use the tested Maven 4 wrapper for builds.
- Pin build plugins and tools. Consumer application dependencies remain consumer-controlled. Spring Boot consumers
  must set `spring-boot.version` themselves.
- Do not change thresholds, lint categories, security policy, protected workflow definitions or suppressions without
  owner approval.
- Do not commit credentials, generated outputs, downloaded vendor images or private test data.
- IntelliJ code style remains the Java formatting standard; formatter CI is optional. Do not execute uncleared Qodana in required CI. Checkstyle and compiler checks remain applicable; #9 is a separate follow-up, not a 1.0 release blocker.
- Open a PR referencing the issue and obtain independent fresh-context AI review of its final head. The sole owner
  explicitly reviews and merges. Agents contribute from forks using their own credentials, not upstream owner access.
  Do not release, publish or modify consumers without explicit owner authorization.
