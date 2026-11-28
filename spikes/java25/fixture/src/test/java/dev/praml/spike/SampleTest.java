package dev.praml.spike;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class SampleTest {
    @Test
    void acceptsOnlyLongEnoughText() {
        var sample = new Sample(2);
        assertEquals(2, sample.getLimit());
        assertFalse(sample.accepts(null));
        assertFalse(sample.accepts("a"));
        assertTrue(sample.accepts("ab"));
    }

    @Test
    void labelsDifferentObjects() {
        assertEquals("text", Sample.label("text"));
        assertEquals("other", Sample.label(25));
    }

    @Test
    void clampsNegativeSize() {
        assertEquals(0, new Java25(-1).size());
        assertEquals(1, new Java25(1).size());
    }
}
