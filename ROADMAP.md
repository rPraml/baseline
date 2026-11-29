# Roadmap

1. #24: simplify Java CI and release preparation; verify Maven 3/Java 25, required positive and negative checks, isolated formatter and published-form POMs. Target PR CI under ten minutes; measure rather than infer hosted time from local builds.
2. Reconcile open work: #3 (verify and adopt ordinary security/CI jobs), #5 (finish 0.1.0 release preparation), #9 (confirm formatter direct use and verify digest updates), #10 (changed/critical coverage design superseded; owner to confirm disposition), #11 (Central namespace and live validation), and #12 (owner-applied protected main and hosted CI timing). Observe advisory SonarQube on main when configured. See the runbooks for evidence and owner actions; no issue is closed and no settings changes are authorized here.
3. Publish 0.1.0 only after explicit owner approval. Pilot the released version in pi-bridge with separate approval, measure friction and fix real gaps. Adopt in Sortghost next, with separate approval.
4. Defer web/container expansion, Dependency-Track, and the independent Ebean #14 experiment. Add only what adoption requires.

Historical reports describe earlier experiments, not current policy. No publication, consumer change, or production deployment is authorized here.
