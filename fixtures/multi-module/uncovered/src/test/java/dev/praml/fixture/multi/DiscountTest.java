package dev.praml.fixture.multi;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

class DiscountTest {

    @Test
    void discountsMembers() {
        assertEquals(50, new Discount().amount(true));
    }
}
