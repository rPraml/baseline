# CI and release

Use short-lived branches, Conventional Commits, protected main, native required GitHub Actions checks and explicit owner squash merge after independent fresh-context AI review. The sole owner can review their own PR; a green check alone does not prove a changed producer is trustworthy. Review workflow, permission and exception changes explicitly.

Fast is targeted local work; Verify runs normal PR gates before handoff. Use extended tests when relevant, not a mandatory parallel framework. Prefer hosted Linux runner tools, pinned actions and standard dependency caching. Aim for PR CI under ten minutes. Keep untrusted PRs away from credentials, privileged runners and release caches.

Run advisory SonarQube on main with standard Maven integration when configured. An outage or skipped analysis is not a pass.

Use official Central publishing and Maven GPG plugins. Validate POMs, required metadata and signatures offline before any authorized upload. Stage as USER_MANAGED; only the owner publishes validated artifacts. Release credentials belong in a protected main-only environment; no mandatory independent rebuild or Git timestamp proof.
