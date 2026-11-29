# Definition of Done

- [ ] Issue scope met; meaningful positive and negative tests pass on the supported toolchain.
- [ ] Strict compilation, formatter, minimal Checkstyle, applicable ArchUnit, JaCoCo and product security/license checks pass without unapproved bypasses. Report advisory SonarQube separately.
- [ ] Document compatibility, exceptions, limitations, CI time, repair attempts and AI costs where measurable.
- [ ] Independent fresh-context AI review of the final diff; owner explicitly reviews gate changes and actual producers, then squash merges. No second human is required for Baseline.
- [ ] For release: verified consumer POMs, Central metadata and signatures, sources/Javadoc for JARs, CycloneDX SBOM, and native runtime tests where claimed. Protected release credentials and explicit owner approval; no autonomous upload or publication.
