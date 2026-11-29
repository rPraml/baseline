# Contributing

Work on assigned issues in short-lived branches. Use Conventional Commits and link the issue in one focused PR. Start with [AGENTS.md](AGENTS.md) and the [standards](STANDARDS.md).

Install JDK 25 and Maven 3.9+; no wrapper is needed. The first build downloads dependencies from public Maven Central. Use `mvn -B -ntp clean install`, then `python3 -B scripts/verify-fixtures.py`. See the [CI runbook](docs/ci-candidate.md) for the other checks. Review formatting changes and retain meaningful tests.

The independent fresh-context AI reviewer checks the final diff. The owner explicitly reviews and squash-merges, verifying workflow changes, gate producers and results. Agents use their own scoped credentials, not owner accounts. No release, settings or consumer changes without separate owner approval.
