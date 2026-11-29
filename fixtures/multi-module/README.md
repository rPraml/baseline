# Multi-module external consumer

This standalone parent resolves `dev.praml:baseline-parent:0.1.0` from the local Maven repository, with no checkout-relative parent. Catalog and checkout use separate packages and JPMS modules. Checkout runs tests against the real catalog dependency. The resource-only JAR has no executable code and explicitly sets `failIfNoTests=false`.

Use Java 25 and installed Maven 3.9+. From the repository root, run `mvn -B -ntp clean install`, then `mvn -B -ntp -f fixtures/multi-module/pom.xml clean verify`. JaCoCo checks each code module. Adding `-Pno-tests` must fail with `project no-tests: No tests to run!`. The repository verifier checks this diagnostic and the positive coverage reports; its separate coverage fixture tests the line and branch thresholds.
