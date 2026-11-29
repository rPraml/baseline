package dev.praml.fixture;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

class ServiceTest {

    @Test
    void lomboksGeneratedGetterAndUserProcessorAreAvailable() {
        assertEquals("dev.praml.fixtures.generic", Service.class.getModule().getName());
        Service service = new Service("hello");

        assertEquals("hello", service.getMessage());
        assertEquals("hello!", service.render("!"));
        assertEquals("generated", GeneratedMarker.value());
    }
}
