# Baseline

Versioned engineering standards and reusable Maven parent candidates for Java 25 applications. **No version has been
released and no consumer is approved for adoption.** This repository records 131 accepted policy decisions and their
compatibility evidence.

- [Standards](STANDARDS.md) · [Java profile](profiles/java.md) · [Testing](profiles/testing.md) · [Security](profiles/security.md)
- [Java pilot readiness, final evidence and #11/#12 checklist](docs/implementation-report-finalization.md)
- [Maven parents: implementation and verification report](docs/maven-parents.md)
- [Maven 4 / Java 25 compatibility spike](spikes/java25/README.md)
- [Definition of Done](DEFINITION_OF_DONE.md) · [Roadmap](ROADMAP.md)

Planned Central coordinates: `dev.praml:baseline-parent`, `dev.praml:baseline-spring-boot-parent`, and
`dev.praml:baseline-checkstyle`. Apache-2.0 applies to repository content under [LICENSE](LICENSE); third-party
notices remain applicable to tools and dependencies. Maven model 4.0.0 consumer POMs are used with pinned Maven
4.0.0-rc-7. The Spring Boot parent requires a consumer-selected BOM version and does not manage application
libraries.

Use `./mvnw clean install` to build the local reference reactor. Before release, satisfy security/SBOM, trusted coverage, Maven Central USER_MANAGED validation/signatures/build-once promotion, and protected-main/independent-approval prerequisites. Any productive consumer pilot still requires explicit owner approval and a provenance-bound, reviewed Baseline version; a candidate pilot is not release clearance. Formatter #9 is a separate follow-up, not a release blocker. No deploy or release action is configured.
