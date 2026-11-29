package dev.praml.fixture;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

class ParentInheritanceIT {

    @Test
    void generatedProcessorApiSurvivesIntegrationTestCompile() {
        assertEquals("generated", GeneratedMarker.value());
    }
}
