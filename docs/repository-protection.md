# Baseline single-owner repository protection (#12)

**Plan only; no settings changed.** Read-only inspection on 2026-11-29: `rPraml/baseline` is a public personal repository
with unprotected `main`, no rulesets or release environments, and `rPraml-ai` still has write access. Actions default
permissions are read-only; Actions PR approval is disabled. The four release secret names currently exist at repository
scope (values were not accessed). That scope is **not** a release credential boundary; complete the checklist before any
production signing or Central staging. No separate human, custom App or external CI is required.

## Exact owner checklist

1. **Access and repository settings.** Keep `rPraml` as the only principal with write/maintain/admin access; remove
   `rPraml-ai`'s upstream write access. Revoke/rotate owner credentials accessible to agents and remove owner sessions,
   PATs, SSH keys and release credentials from agent environments. Agents may propose changes from forks with their own
   credentials; use the owner workstation for upstream merges/settings/releases. Enable squash merge only (default squash
   title: PR title); disable merge commits, rebase and auto-merge. Retain Actions default read-only token permissions,
   disable Actions PR creation/approval, require approval for all external contributors' fork workflows, and retain secret
   scanning/push protection. Use GitHub-hosted PR runners and full-SHA-pinned Actions; no PR release credentials.
2. **Branch ruleset `Baseline protected main`.** Active; target `refs/heads/main`; no excludes or bypass actors.
   Restrict deletions, block force pushes, require linear history and a pull request. Allowed method: squash. Set required
   approvals to **0**; disable required CODEOWNERS and most-recent-push approvals (the owner cannot approve their own PR).
   Require conversation resolution. Require the checks below with expected source **GitHub Actions** (App ID `15368`,
   not "any source") and **require branches to be up to date**. No merge queue or direct-push bypass for agents or owner.
3. **Release environments `release-signing` and `central-staging`.** For each: selected deployment branches and tags,
   add a **branch** rule `main` only; no tags. Required reviewer: **`rPraml`** only. **Prevent self-review: off** so the
   owner can approve their own dispatch. **Allow administrators to bypass: off**; approving as reviewer is not a bypass.
   Re-store `GPG_PRIVATE_KEY` and `GPG_PASSPHRASE` in `release-signing`; `CENTRAL_USERNAME` and `CENTRAL_PASSWORD`
   in `central-staging`. Verify the environment copies then delete repository-level copies; names stay unchanged.
   Rotate credentials if their confidentiality cannot be established. Set the only additional release variable,
   `BASELINE_GPG_FINGERPRINT`, in `release-signing` ([commands](release-central.md#owner-setup-before-any-credentialed-run)).
4. **Release tags.** Active tag ruleset `Baseline release tag creation`, target `refs/tags/v*`, restrict creations,
   bypass **Repository administrator** only (owner). Separate active ruleset `Baseline immutable release tags`, same
   target, restrict updates/deletions with no bypass. Owner verifies the signed annotated tag before pushing; signed
   commits are not a substitute for verifying the tag. No tag is created during setup.

### Required status check names (exact)

From the [PR workflow](../.github/workflows/pr-validation.yml), including the reused Java jobs:

| Required check | Evidence |
| --- | --- |
| `java / Maven, coverage, SBOM and licenses` | Verify, including Deep/PIT and OSV |
| `java / Gitleaks (redacted)` | Introduced-history scan |
| `Parent compatibility and negative controls` | Real consumer builds and failure fixtures |
| `Spring Boot native executable runtime` | Actual executable and negative control |
| `Script regression tests` | Policy and tool regression tests |
| `Central bundle rehearsal (ephemeral key)` | Reproducibility, isolated resolution and signing without production credentials |

Do not require SonarQube or formatter checks. Preserve the configured Sonar mode and existing security/quality thresholds.

## Owner review is mandatory; check success is not approval

Native required checks bind the context and GitHub Actions source, **not the workflow file or its revision**. A PR can
change a workflow, local action, test, policy or script, and report apparent success (including skipped jobs or a
same-name check from another Actions workflow). GitHub status requirements alone do not prevent that. Likewise, the
owner can change the ruleset itself. The following review is the compensating control, not a GitHub-enforced approval:

- Obtain independent fresh-context AI review of the exact PR head before the owner reviews. The reviewer has no
  approval, merge or release authority. The owner reviews the full diff, verifies the run is the intended **Baseline
  Java PR validation** workflow for that PR and current head/base, and checks that all six jobs actually ran and
  succeeded, not just the aggregate green badge. A new head or changed merge/base evidence requires revalidation.
  Record the reviewed head SHA, review outcome and Actions run in the PR; only the owner may squash-merge it.
- Explicitly review changes affecting `.github/`, workflow permissions, build/wrapper/plugin configuration, scripts,
  inventories, fixtures, evidence/N/A logic, thresholds and exceptions against the reviewed `main` baseline. Compare
  actual workflow/source and logs; require real positive and negative controls (including skip/stale-evidence rejection
  where applicable). Keep existing required names during upgrades where possible; if a name must change, coordinate
  the ruleset update and prove the replacement is passing before removing the old requirement. Never accept a spoof,
  waived threshold, missing evidence or skipped gate to unblock a merge. Record explicit owner consent to gate changes
  on the reviewed SHA; if evidence is ambiguous, stop. Roll back via a protected PR, not by disabling a check.

## Bootstrap and verification (owner only)

Freeze merges and credentialed release while configuring access, rules and environments. The checks already ran on
PR #22; use their exact names when creating the ruleset. Start with the reviewed workflow diff and independent review
record for that PR, not an unreviewed check result. Confirm via disposable, unmerged PRs that missing/failing checks,
stale branches and direct pushes block merge. Inspect a legitimate run and confirm that PR modifications to check
producers would be caught by review, not automatically by source binding. Test `main`-only environment access and
sole-owner approval without production credentials before a credentialed run. No live Central operation is needed.

The first [PR #22 hosted run](https://github.com/rPraml/baseline/actions/runs/46296127828) took **5m47s**;
Central rehearsal took **2m27s**. This is representative hosted evidence, not a separately measured cold/warm cache
or ruleset enforcement test. The owner must verify applied settings before release.
