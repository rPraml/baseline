package dev.praml.boot;

import org.junit.jupiter.api.Tag;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

@Tag("jpms-runtime")
class ModuleRuntimeIT {

    @Test
    void supportedConfigurationUsesNamedModule() {
        assertEquals("dev.praml.fixtures.boot", BootApplication.class.getModule().getName());
    }
}
