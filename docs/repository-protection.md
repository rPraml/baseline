# Repository protection (#12)

Plan only; **no settings or credentials were changed**. Confirm actual repository settings before release. Keep owner and release credentials off agent environments. For Baseline, agents contribute from forks with their own scoped identity and have no upstream write access. This keeps them from merging an otherwise eligible PR under the sole-owner zero-approval rules. Agents cannot bypass protections, merge, alter settings, sign releases or publish.

## Owner setup

- Protect `main`: require current-base PRs, conversation resolution, required Actions checks, linear history and squash-only merges; block direct pushes, force pushes and deletion. Use no bypass actor. Baseline has one human owner; set required approval count to zero so the owner can review their own PR, and rely on the explicit owner review below (no second human or check controller).
- Before enabling agent PR runs, remove agent upstream write access and remove any legacy repository-level release secrets and `BASELINE_SONAR_TOKEN`; rotate if potentially exposed. Deleting a workflow alone does not protect repository-scoped secrets from a same-repository PR.
- Use GitHub-hosted runners with read-only default Action tokens; disable Action PR approval, require workflow approval for all external fork contributors and keep secret scanning/push protection where available. Before approving a fork run, inspect the proposed workflow and launcher. The formatter variable holds the reviewed workflow closed, not arbitrary PR modifications. Until direct-use clearance, do not authorize a run that could bypass the hold. Use pinned actions; no `pull_request_target` or credentialed runner/cache for untrusted PRs.
- Protect signed `v*` tags from unauthorized creation or modification. Use the workstation-only [release runbook](release-central.md). No approval is implied by a clean Actions result.

### Required status check names

Bind the check names to **GitHub Actions**, with PR branches up to date. Confirm the names against the first actual passing run of [Baseline Java CI](../.github/workflows/pr-validation.yml) (no hosted #24 run yet):

| Required check | Evidence |
| --- | --- |
| `Maven verify and product security` | Verify, installed consumers, negative fixtures, dependency security |
| `Gitleaks (redacted)` | Introduced history or main history |
| `IntelliJ formatter (Qodana Community)` | Required format check and negative control; blocked until direct-use confirmation |
| `Central bundle rehearsal (ephemeral key)` | No-upload tool and metadata/signature/SBOM checks |
| `Spring Boot native executable runtime` | Startup and invalid-configuration control |

SonarQube is advisory, not required. If old names are already required, coordinate owner review and verify their replacements on the exact PR before switching; do not disable a failing gate to unblock merge.

## Review and evidence

Native status checks bind a context and app, not the workflow revision. Require independent fresh-context AI review of the final head and explicit owner review of the diff and actual run, including workflow, permission and threshold changes. Verify the jobs actually ran at the current head/base, record the reviewed SHA and Actions results, then the owner squash-merges. A changed head needs revalidation.

Check via unmerged PRs that a stale base and missing/failing checks block merges; verify the no-bypass settings. The prior [PR #22 hosted run](https://github.com/rPraml/baseline/actions/runs/46296127828) took 5m47s under the old workflow. It does not measure the replacement or demonstrate settings enforcement.
