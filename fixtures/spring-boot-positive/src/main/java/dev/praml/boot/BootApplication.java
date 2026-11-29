package dev.praml.boot;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication(proxyBeanMethods = false)
public class BootApplication {

    public static void main(String[] args) {
        try (var context = SpringApplication.run(BootApplication.class, args)) {
            System.out.println("BASELINE_MODULE=" + context.getBean(BootApplication.class).getClass().getModule().getName());
        }
    }
}
