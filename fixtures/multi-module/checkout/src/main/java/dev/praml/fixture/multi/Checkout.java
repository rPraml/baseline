package dev.praml.fixture.multi;

/**
 * Calculates a checkout total from catalog prices.
 */
public final class Checkout {

    /**
     * Returns the price of two units of the selected product.
     */
    public int total(boolean premium) {
        return new Catalog().unitPrice(premium) * 2;
    }
}
