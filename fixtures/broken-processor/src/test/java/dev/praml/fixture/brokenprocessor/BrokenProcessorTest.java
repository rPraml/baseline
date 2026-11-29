package dev.praml.fixture.brokenprocessor;

import java.lang.reflect.InvocationHandler;
import java.lang.reflect.Proxy;
import java.util.Set;
import javax.annotation.processing.RoundEnvironment;
import javax.lang.model.element.TypeElement;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;

class BrokenProcessorTest {

    @Test
    void processorFailureIsNotSuppressed() {
        BrokenProcessor processor = new BrokenProcessor();
        RoundEnvironment activeRound = round(false);

        org.junit.jupiter.api.function.Executable failure = () -> processor.process(Set.of(typeElement()), activeRound);
        assertThrows(IllegalStateException.class, failure);
        assertFalse(processor.process(Set.of(), round(false)));
        assertFalse(processor.process(Set.of(typeElement()), round(true)));
    }

    private static RoundEnvironment round(boolean processingOver) {
        InvocationHandler handler = (proxy, method, arguments) -> {
            if (method.getName().equals("processingOver")) {
                return processingOver;
            }
            return Set.of();
        };
        ClassLoader loader = RoundEnvironment.class.getClassLoader();
        Class<?>[] interfaces = {RoundEnvironment.class};
        Object proxy = Proxy.newProxyInstance(loader, interfaces, handler);
        return (RoundEnvironment) proxy;
    }

    private static TypeElement typeElement() {
        InvocationHandler handler = (proxy, method, arguments) -> null;
        ClassLoader loader = TypeElement.class.getClassLoader();
        Class<?>[] interfaces = {TypeElement.class};
        Object proxy = Proxy.newProxyInstance(loader, interfaces, handler);
        return (TypeElement) proxy;
    }
}
