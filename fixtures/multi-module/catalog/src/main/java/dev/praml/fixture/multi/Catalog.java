package dev.praml.fixture.multi;

/**
 * Prices for a small catalog, in cents.
 */
public final class Catalog {

    /**
     * Returns the unit price for the selected product.
     */
    public int unitPrice(boolean premium) {
        if (premium) {
            return 250;
        }
        return 100;
    }
}
