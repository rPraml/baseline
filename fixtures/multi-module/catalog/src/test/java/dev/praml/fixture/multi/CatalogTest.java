package dev.praml.fixture.multi;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

class CatalogTest {

    @Test
    void pricesBothProducts() {
        Catalog catalog = new Catalog();
        assertEquals(250, catalog.unitPrice(true));
        assertEquals(100, catalog.unitPrice(false));
    }
}
