package dev.praml.fixture;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

class ParentInheritanceIT {

    @Test
    void generatedProcessorApiSurvivesIntegrationTestCompile() {
        assertEquals("dev.praml.fixtures.generic", Service.class.getModule().getName());
        assertEquals("generated", GeneratedMarker.value());
    }
}
