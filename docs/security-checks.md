# Candidate Maven SBOM / OSV check (issue #3)

This is **partial, diagnostic implementation**, not a complete Verify gate or clearance. No workflow, coverage,
formatter, publication, infrastructure, consumer or gate-policy changes are included. Run only trusted build code in
an isolated, credential-free environment; Maven plugins and project extensions execute code. Protect the check,
tool, dependencies, inputs and required status outside the PR's control before any CI use. Never feed it an SBOM
supplied by an untrusted PR and call that a verified inventory.

## Reproduction

On Linux amd64 with Java 25, Maven 4 and network access, in a clean checkout, generate an aggregate CycloneDX JSON
from the actual project root with the pinned plugin (adjust the `-f` argument). For the repository's multi-module
fixture, after its parent artifacts are installed locally:

```sh
./mvnw -B -f fixtures/multi-module/pom.xml \
  org.cyclonedx:cyclonedx-maven-plugin:2.9.1:makeAggregateBom \
  -DoutputFormat=json -DoutputName=baseline-security-bom \
  -DincludeTestScope=false -DincludeProvidedScope=true -DincludeRuntimeScope=true \
  -DincludeCompileScope=true -DincludeSystemScope=true
curl -fsSL -o osv-scanner https://github.com/google/osv-scanner/releases/download/v2.7.1/osv-scanner_linux_amd64
printf '%s  %s\n' fb7dab19a8bd9bbe5c3189f09d4b7ee1820c9553a23bac202648a56efd2f6ee8 osv-scanner | sha256sum -c -
chmod +x osv-scanner
python3 -B scripts/security_osv.py --scanner ./osv-scanner \
  --sbom fixtures/multi-module/target/baseline-security-bom.json
python3 -B -m unittest discover -s scripts -p test_security_osv.py -v
python3 -B scripts/security_osv.py --scanner ./osv-scanner --sbom fixtures/security/vulnerable.cdx.json
```

The last command deliberately fails: the synthetic fixture contains known-vulnerable Log4j. Keep the tool outside the
checkout in actual use. The scanner binary is pinned to the official release digest in the script as well as above;
other platforms/versions require a reviewed update. OSV requires network access. Generated SBOM and scanner output
may reveal dependency details; treat as potentially sensitive and remove temporary PR artifacts. The wrapper copies the
BOM into an isolated temporary directory, passes an empty scanner configuration and requests all vulnerabilities.
It rejects malformed/empty inventories, unversioned/non-Maven component purls, scanner errors, invalid reports and
any findings. Exit 1 means findings; exit 2 means error or unresolved clearance. Even no findings exits 2: owner
policy for score authority/version and unscored findings and project-specific license allowlists remains unresolved.
No finding suppression or exception mechanism is supplied. OSV's `--sbom` option is deprecated in 2.7.1; its
replacement and supported SBOM naming must be revalidated on updates.

## Limits and evidence

The Maven invocation is an example, not trusted orchestration. The wrapper does not generate the BOM or bind it to a
clean build. A fabricated, stale or incomplete but syntactically valid BOM can produce a no-findings diagnostic. The
aggregate plugin output must be independently reconciled with each module's resolved transitive dependency graph,
scopes, profiles, classifiers, embedded/shaded/native code and shipped artifacts. Test dependencies are excluded by
the example; build plugins, toolchains and container images are not covered. The choice of deployment/build/test
scope is not yet owner-approved. A release SBOM must be bound to the exact released bytes and published through a
separately authorized release process; neither is implemented. No OSV result proves absence of vulnerabilities or
feed completeness. All findings are conservatively blocked, not a final implementation of the CVSS >=7 threshold;
no unscored finding is silently cleared.

Local evidence: Maven 4.0.0-rc-7 / Azul Java 25 with CycloneDX plugin 2.9.1 produced a 1.6 aggregate of three
components for `fixtures/multi-module` (about 3 seconds warm). OSV 2.7.1 scanned that BOM with no reported findings;
the wrapper correctly returned 2, not clearance. OSV detected the synthetic Log4j 2.14.1 negative and the wrapper
returned 1. Six Python tests cover valid/invalid inventory, digest mismatch, scanner/report errors, findings and
unresolved no-findings. These checks do not demonstrate complete dependency resolution or exercise release SBOMs.

Still required: Gitleaks and GitHub Secret Scanning where available, license allowlist/obligation review, image Trivy,
CodeQL where available, signatures/provenance, protected trusted enforcement and the other applicable security profile
checks. No license approval, image clearance, exceptions, independent review or human approval is implied. See the
[security spike](../spikes/java25/security/README.md) for CVSS source ambiguity and historical image triage;
Dependency-Track remains deferred. Hosted CI timing/cost and scanner feed freshness were not measured.
