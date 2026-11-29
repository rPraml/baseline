package example.baseline;

/**
 * Synthetic API for the Central loopback fixture.
 */
public final class Answer {
    private Answer() {
    }

    /**
     * Returns the fixture value.
     *
     * @return the fixture value
     */
    public static int value() {
        return 42;
    }
}
