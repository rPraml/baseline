package dev.praml.boot;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

class BootApplicationIT {

    @Test
    void applicationRunsInNamedModule() {
        assertEquals("dev.praml.fixtures.boot", BootApplication.class.getModule().getName());
        BootApplication.main(new String[]{"--spring.main.web-application-type=none", "--spring.main.banner-mode=off"});
    }
}
