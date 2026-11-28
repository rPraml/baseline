package dev.praml.spike;

/**
 * Exercises flexible constructor bodies, finalized in Java 25.
 */
public final class Java25 {
    private final int size;

    public Java25(int size) {
        this.size = Math.max(size, 0);
        super();
    }

    public int size() {
        return size;
    }
}
