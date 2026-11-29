# Baseline architecture

## Context and scope

Baseline provides build conventions, not a runtime framework. The 0.1.0 goal is a usable Java parent for pi-bridge. The owner controls Central publication and consumer adoption.

```mermaid
C4Context
    Person(owner, "Owner", "Reviews, releases and authorizes adoption")
    System(baseline, "Baseline", "Maven parents and CI guidance")
    System_Ext(central, "Maven Central", "Hosts signed versioned artifacts")
    System_Ext(consumer, "pi-bridge", "First planned consumer")
    Rel(owner, baseline, "Reviews and maintains")
    Rel(owner, central, "Stages and publishes")
    Rel(consumer, central, "Resolves pinned Baseline parents")
```

## Building blocks

`baseline-parent` manages Java compilation, analysis and JVM tests. `baseline-spring-boot-parent` adds Boot build defaults without selecting the Boot BOM for consumers. `baseline-checkstyle` carries versioned rules. Reference fixtures exercise inheritance and failure cases; they are not released. Actions verify the checkout; the official Maven plugins prepare the signed release bundle separately.

There is no Java runtime dependency from products to Baseline. Product boundaries are tested with ArchUnit where useful. See [JPMS decision](adr-001-jpms.md) for background and the [Java profile](../profiles/java.md) for current policy.
