package dev.praml.fixture;

import org.junit.jupiter.api.Tag;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

@Tag("jpms-runtime")
class ModuleRuntimeTest {

    @Test
    void productionClassBelongsToNamedModule() {
        assertEquals("dev.praml.fixtures.generic", Service.class.getModule().getName());
    }
}
