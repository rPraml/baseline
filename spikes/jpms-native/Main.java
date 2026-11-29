package dev.praml.jpmsnative;

public final class Main {
    private Main() {
    }

    public static void main(String[] args) {
        Module module = Main.class.getModule();
        if (!module.isNamed() || !"dev.praml.jpmsnative".equals(module.getName())) {
            throw new IllegalStateException("Expected named module, got " + module);
        }
        System.out.println("BASELINE_MODULE=" + module.getName());
    }
}
