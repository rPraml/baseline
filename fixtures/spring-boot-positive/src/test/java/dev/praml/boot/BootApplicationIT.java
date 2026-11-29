package dev.praml.boot;

import org.junit.jupiter.api.Test;

class BootApplicationIT {

    @Test
    void applicationRunsInNamedModule() {
        BootApplication.main(new String[]{"--spring.main.web-application-type=none", "--spring.main.banner-mode=off"});
    }
}
