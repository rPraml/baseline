# Java profile

- Java 25 LTS; installed Maven 3.9+. Pin build plugins; consumers manage application dependency versions and Spring Boot BOM. Verify supported combinations, including annotation processing and Lombok where used.
- Compiler warnings are errors. Retain Error Prone, JSpecify/NullAway and minimal Checkstyle (including no wildcard imports). Scope compiler JVM access to compiler tooling and document suppressions.
- IntelliJ's versioned Baseline scheme is canonical: four spaces, eight-space continuation, 140-column margin, braces, multiline methods, alphabetical imports and separate final static group. Required CI uses the official JetBrains Qodana JVM Community image by digest, with Renovate updates. Check only the intended sources, with no network, credentials or privilege and read-only source where feasible. No custom image or redistribution claim.
- Use modern Java and targeted, explained exceptions. ArchUnit boundaries are ordinary JUnit tests where meaningful. SonarQube is advisory on main initially, through the Maven plugin.
- JPMS and PIT are optional. Preserve named-module tests where useful; classpath AOT/native is fine. Test the actual native executable and negative cases before claiming native support.
