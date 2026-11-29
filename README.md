# Baseline

Baseline is a small set of engineering standards and Maven build defaults for Java 25 products. **0.1.0 is not released.** The first planned adopter is pi-bridge, followed by Sortghost, each with separate owner approval.

- [Standards](STANDARDS.md) · [Definition of Done](DEFINITION_OF_DONE.md) · [Roadmap](ROADMAP.md)
- [Maven parents](docs/maven-parents.md) · [CI](docs/ci-candidate.md) · [Formatter](docs/formatter.md) · [Security](docs/security-checks.md)
- [Central release runbook](docs/release-central.md) · [Repository protection](docs/repository-protection.md)
- [Architecture](docs/architecture.md) · [Contributing](CONTRIBUTING.md)

Use an installed Maven 3.9+ and JDK 25. Run `mvn -B -ntp clean install` to test and install the parents and reference fixtures locally. Run `python3 -B scripts/verify-fixtures.py` for isolated consumer and intentional-failure tests. Neither operation deploys anything.

Baseline is [Apache-2.0 licensed](LICENSE); upstream tools have their own terms. Earlier spike and implementation reports are historical evidence, not current policy.
