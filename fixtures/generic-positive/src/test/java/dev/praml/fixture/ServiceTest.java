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

    @Test
    void renderAcceptsAnEmptyMessage() {
        Service service = new Service("");

        assertEquals(" 世界 ", service.render(" 世界 "));
    }

    @Test
    void renderWithAnEmptySuffixPreservesTheMessage() {
        Service service = new Service(" café ");

        assertEquals(" café ", service.render(""));
    }

    @Test
    void getterPreservesWhitespaceAndUnicode() {
        Service service = new Service("\tこんにちは  ");

        assertEquals("\tこんにちは  ", service.getMessage());
    }

    @Test
    void repeatedRendersWithDifferentSuffixesDoNotChangeTheGetterValue() {
        Service service = new Service("café ");

        assertEquals("café 世界", service.render("世界"));
        assertEquals("café ", service.getMessage());
        assertEquals("café !", service.render("!"));
        assertEquals("café ", service.getMessage());
    }
}
