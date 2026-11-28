package example.baseline;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

class AnswerTest {
    @Test
    void returnsFixtureValue() {
        assertEquals(42, Answer.value());
    }
}
