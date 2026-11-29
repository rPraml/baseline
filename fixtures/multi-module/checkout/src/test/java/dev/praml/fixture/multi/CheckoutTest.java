package dev.praml.fixture.multi;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

class CheckoutTest {

    @Test
    void usesCatalogPrices() {
        Checkout checkout = new Checkout();
        assertEquals(500, checkout.total(true));
        assertEquals(200, checkout.total(false));
    }
}
