package dev.praml.fixture.checkout;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

class CheckoutTest {

    @Test
    void usesCatalogPrices() {
        assertEquals("dev.praml.fixtures.checkout", Checkout.class.getModule().getName());
        Checkout checkout = new Checkout();
        assertEquals(500, checkout.total(true));
        assertEquals(200, checkout.total(false));
    }
}
