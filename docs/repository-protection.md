# Owner approval plan: protect `rPraml/baseline` (#12)

**Proposed, not applied.** GitHub REST read-only inspection on 2026-11-29: public user-owned repository, default
`main`, no rulesets/effective rules/classic protection on `main`, no environments. Squash, merge commits and rebase
are all enabled. `rPraml` is admin and `rPraml-ai` has write access. Actions are enabled, with default read and
Actions PR creation/approval disabled; allowed actions is unrestricted and full-SHA pinning is not enforced in settings.
GitHub secret scanning and push protection are enabled. This task did not change any of these settings.

## Trust model and required names

An Actions-origin check alone is not trusted: a PR can modify its workflow or scripts and return success under the
same check name from the same `github-actions` App (ID `15368`). A base-version `pull_request_target` controller
alone does not fix that if the merge rule only binds the name to GitHub Actions. Do not require those checks by name
from "any source" or substitute them for the trusted check. Do not give a `pull_request_target` job with credentials
access to untrusted checkout execution, artifacts, secrets or caches.

This personal repository can use public repository [rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets),
CODEOWNERS and [protected environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments).
Do not assume organization/Enterprise required-workflow rules are available here. Proposed trust anchor: a dedicated owner-operated
GitHub App, installed **only** on `rPraml/baseline`, named `Baseline Trusted Gates`. It needs pull requests and
contents read, Checks write, and no contents write, administration, merge, Actions approval or ruleset bypass.
Keep its signing key and its trusted runner configuration outside the source repository and away from agents.
Until the owner provisions and verifies that source, **#12 is not complete; do not publish**.

| Context (case-sensitive) | Role |
| --- | --- |
| `Baseline trusted / Verify` | **Only required status check.** Bind expected source to the installed `Baseline Trusted Gates` App (its real integration ID after registration/first successful check). |
| `java / Maven, coverage, SBOM and licenses` | Actions diagnostic name; trusted check must independently cover the same Verify and Deep/PIT policy. |
| `java / Gitleaks (redacted)` | Actions diagnostic name; trusted check must require the equivalent history scan. |
| `Parent compatibility and negative controls` | Actions diagnostic name; trusted check must require the same suite. |
| `Spring Boot native executable runtime` | Actions diagnostic name; trusted check must require actual executable runtime and its negative control. |
| `Script regression tests` | Actions diagnostic name; trusted check must require regression tests. |
| `Central bundle rehearsal (ephemeral key)` | New Actions diagnostic; trusted check must require credential-free release rehearsal for 0.1.0. |

The trusted App/controller takes repository and PR identifiers from authenticated GitHub events, fetches the PR and
its current base, head and GitHub-generated test merge SHA from GitHub, verifies both merge parents and checks
`base == current main`, and evaluates the exact merge tree against reviewed policy from the protected base.
Run the equivalents above using base-pinned workflow, verifier, inventory, thresholds and exception definitions (not
candidate definitions); also run candidate tests in an unprivileged worker where necessary. Keep check publishing in
a separate trusted controller. Build workers are disposable, have no repository credential, environment secret, App
key or write token, cannot access the controller, and cannot share a privileged cache. Use the protected harness to
select Maven goals, validate effective gate configuration and launch a clean build; generate independent reports
outside the build user's writable area. Bind evidence to base/head/merge SHA, policy SHA and run identity; re-fetch
before emitting `success` on the exact current test merge SHA only. Do not trust candidate status text, pre-existing
reports or a successful process exit in lieu of gate evidence. Require every applicable result to be a real success,
not a skipped/neutral/cancelled job; absent, stale, mismatched or ambiguous evidence blocks. Prove skip/replay and
fabricated-report negative controls before activation. For changed-coverage N/A use only the existing approved
trusted automated non-executable proof. Re-evaluate on synchronization, main advances and policy changes. Optional
formatter and Sonar are not inputs to this check. Preserve existing Sonar mode semantics in its separate workflow.

## Exact settings to apply after owner approval

- Repository → General: permit **squash** only, squash title default **pull request title** (Conventional Commits);
  disable merge commits, rebase, auto-merge. No merge queue in this plan. Use PRs from forks for agents; remove
  source repository write access from `rPraml-ai` and remove owner PAT/SSH/GH CLI credentials from agent execution.
  Agents must not hold owner, collaborator-reviewer, App or release credentials, or approve or merge under a human account.
- Commit `.github/CODEOWNERS` on the trusted base: `* @rPraml @SECOND_HUMAN` (replace with an explicitly selected
  second human who has write access and is not an agent identity). The default owner rule covers the CODEOWNERS file,
  workflows, gate scripts, tests, thresholds and exception files too. Restrict write/maintain/admin review eligibility
  to named humans (apart from a narrowly scoped check-publishing App). For gate/policy changes the trusted App must
  require recorded consent by the verified owner account bound to the current PR head and policy digest, in addition
  to GitHub's independent reviewer requirement. The protected policy classifies affected paths, including changes
  to gate-relevant POM/plugin configuration, inventories and exceptions. If the owner authors the PR, the second human
  must approve it. A new head invalidates owner consent as well as stale approvals.
- Rules → Rulesets → new **branch** ruleset `Baseline protected main`: **Active**, target exactly `refs/heads/main`,
  no excludes, **empty bypass list** (including admins and Apps). Enable restrict deletions, block force pushes,
  require linear history and require a pull request. PR settings: squash only; **1** approval, dismiss stale approvals,
  require code-owner review, require approval of most recent reviewable push by someone other than pusher, resolve
  all conversations. Enable required status checks: `Baseline trusted / Verify`, expected source **Baseline Trusted
  Gates** (not GitHub Actions), **require branches to be up to date**. Do not enable ordinary commit-signing, restrict
  updates (would block normal merge), or require optional Sonar, formatter, or historical draft check names.
- Rules → Rulesets → `Baseline release tag creation`: **Active**, tags `refs/tags/v*`, restrict creations; bypass
  role **Repository administrator** only (the owner, after removing agent access). Separately `Baseline immutable
  release tags`: **Active**, same target, no bypass, restrict updates and deletions. Require an owner-verified signed
  **annotated tag** in the human release procedure (a signed-commit ruleset is not signed-tag verification).
- Actions: retain default read-only workflow token and disable Actions PR creation/approval. Use GitHub-hosted,
  credential-free PR runners, no untrusted jobs on privileged runners; use the public fork approval policy requiring
  approval for all outside collaborators. Use full-SHA-pinned actions (enable the settings enforcement where offered
  after auditing workflows), keep secret scanning/push protection enabled, and review new Actions/workflow permissions.
- Environments `release-signing` and `central-staging`: **selected branches and tags**, add a **branch** rule `main`
  only (no tag rules). Both: required reviewers = named independent human release reviewer(s), **prevent self-review**
  on, **allow administrators to bypass** off. This needs at least two separately controlled humans (dispatcher and
  approver; GitHub requires only one listed reviewer to approve each job, never the dispatcher). Add only the
  [documented environment-scoped secrets](release-central.md) after proving these protections. Do not turn on
  repository-wide release credentials. Keep Portal publication rights human-controlled; separate staging from publish.

## Bootstrap and later policy upgrades

1. Owner freezes merges/release, rotates or removes owner credentials from agent access, selects the second human,
   provisions the App/controller, and reviews the exact base policy SHA and CODEOWNERS independently. No production
   secrets during bootstrap. For the one-time bootstrap PR, independently review the actual diff and exact test
   evidence from the external trusted runner/App; if current `main` lacks the rehearsal, validate the candidate in
   a sandbox with separately reviewed tests/commands. Never use a PR-controlled check as bootstrap evidence.
2. Under explicit owner authorization, activate the main ruleset only with the independent check provisioned and the
   reviewed CODEOWNERS present on the base. If CODEOWNERS is not present yet, the owner alone may squash the manually
   reviewed bootstrap PR in a frozen window **before** activation, then immediately activate and verify protection.
   Failure to provision the App/check or a second eligible human means keep release blocked; don't allow an agent bypass
   or replace it with a spoofable check. Test on disposable, unmerged PRs: direct push, no approval, stale approval,
   stale base, missing/failing/stale results, and a same-name check from an untrusted workflow must not allow merge.
   Confirm a clean PR has both independent approval and a successful App check. Separately test environment denial
   from a non-main branch and self-approval using dummy secrets before provisioning real secrets.
3. For a policy upgrade, keep the last trusted policy enforcing the PR and also run the proposed policy in shadow
   against the exact candidate, with positives and known failures. Require independent review and explicit owner
   approval of policy effects, including changes to the App/configuration. After squash, owner pins the new reviewed
   main SHA in the external runner, invalidates/rechecks old evidence, then promotes it; keep the same required check
   name/source. Freeze merges during cutover until a known-good and known-bad PR behave correctly. If rollback is
   needed, restore the previous reviewed policy in the external runner and revert through a protected PR; never
   disable a gate to obtain a green result. Review admin/ruleset audit state and release environments before release.

## Hosted CI timing evidence

The successful [PR #21 hosted run](https://github.com/rPraml/baseline/actions/runs/46286321891) took 5m43s end-to-end
(API creation to update). Job durations (including tool setup): Maven/coverage/security 1m24s, Gitleaks 7s, parent
compatibility 5m39s, Boot native 3m41s, scripts 22s. These jobs use separate hosted runners without dependency caching
between jobs; this is representative evidence, not a separately measured provisioning or warm-cache benchmark for the
trusted App. Before #12 sign-off, record queue/setup/build times and wall cost for an empty-cache and repeat run of the
actual trusted checks (including Central rehearsal), and compare the critical path with the 10-minute target without
relaxing checks. No repository settings or trusted-check replay tests were changed/performed by this PR.
