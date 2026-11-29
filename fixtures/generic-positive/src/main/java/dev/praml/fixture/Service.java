package dev.praml.fixture;

import lombok.Getter;
import org.jspecify.annotations.NullMarked;

@NullMarked
@Getter
public final class Service {

    private final String message;

    public Service(String message) {
        this.message = message;
    }

    public String render(String suffix) {
        return message + suffix;
    }
}
