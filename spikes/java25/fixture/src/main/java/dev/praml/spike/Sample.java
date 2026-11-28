package dev.praml.spike;

import lombok.Getter;
import lombok.RequiredArgsConstructor;
import org.jspecify.annotations.NullMarked;
import org.jspecify.annotations.Nullable;

/**
 * Demonstrates Lombok, JSpecify and Java 25 syntax in a single compilation.
 */
@NullMarked
@RequiredArgsConstructor
public final class Sample {
    @Getter
    private final int limit;

    public boolean accepts(@Nullable String text) {
        return text != null && text.length() >= limit;
    }

    public static String label(Object value) {
        return switch (value) {
            case String s -> s;
            default -> "other";
        };
    }
}
