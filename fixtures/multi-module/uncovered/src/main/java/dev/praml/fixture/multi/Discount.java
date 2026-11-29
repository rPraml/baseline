package dev.praml.fixture.multi;

/**
 * Calculates an order discount.
 */
public final class Discount {

    /**
     * Returns the discount in cents for an order.
     */
    public int amount(boolean member) {
        if (member) {
            return 50;
        }
        return 0;
    }
}
