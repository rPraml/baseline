package dev.praml.fixture;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

class ServiceTest {

    @Test
    void lomboksGeneratedGetterAndUserProcessorAreAvailable() {
        Service service = new Service("hello");

        assertEquals("hello", service.getMessage());
        assertEquals("hello!", service.render("!"));
        assertEquals("generated", GeneratedMarker.value());
    }
}
