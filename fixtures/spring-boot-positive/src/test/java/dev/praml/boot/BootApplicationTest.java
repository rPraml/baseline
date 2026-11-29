package dev.praml.boot;

import org.junit.jupiter.api.Test;
import org.springframework.boot.SpringBootVersion;

import static org.junit.jupiter.api.Assertions.assertEquals;

class BootApplicationTest {

    @Test
    void consumerBomVersionControlsSpringBootDependencies() {
        assertEquals("dev.praml.fixtures.boot", BootApplication.class.getModule().getName());
        assertEquals("4.0.10", SpringBootVersion.getVersion());
        BootApplication.main(new String[]{"--spring.main.web-application-type=none", "--spring.main.banner-mode=off"});
    }
}
