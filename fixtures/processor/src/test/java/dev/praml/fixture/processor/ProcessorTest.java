package dev.praml.fixture.processor;

import java.io.IOException;
import java.io.StringWriter;
import java.lang.reflect.InvocationHandler;
import java.net.URI;
import java.util.Set;
import javax.annotation.processing.Filer;
import javax.annotation.processing.ProcessingEnvironment;
import javax.annotation.processing.RoundEnvironment;
import javax.lang.model.element.TypeElement;
import javax.tools.SimpleJavaFileObject;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

class ProcessorTest {

    @Test
    void generatesSourceWithoutClaimingItsAnnotation() {
        StringWriter output = new StringWriter();
        MarkerProcessor processor = processor(output, false);

        assertFalse(processor.process(Set.of(typeElement()), round(false)));
        assertTrue(output.toString().contains("class GeneratedMarker"));
    }

    @Test
    void ignoresEmptyAndFinalRounds() {
        MarkerProcessor processor = processor(new StringWriter(), false);

        assertFalse(processor.process(Set.of(), round(false)));
        assertFalse(processor.process(Set.of(typeElement()), round(true)));
    }

    @Test
    void reportsFilerFailures() {
        MarkerProcessor processor = processor(new StringWriter(), true);

        org.junit.jupiter.api.function.Executable operation = () -> processor.process(Set.of(typeElement()), round(false));
        IllegalStateException exception = assertThrows(IllegalStateException.class, operation);

        assertEquals("Cannot generate marker fixture", exception.getMessage());
    }

    private static MarkerProcessor processor(StringWriter output, boolean fail) {
        Filer filer = (Filer) proxy(Filer.class, (method, arguments) -> {
            if (fail) {
                throw new IOException("fixture failure");
            }
            return new SimpleJavaFileObject(URI.create("string:///GeneratedMarker.java"), javax.tools.JavaFileObject.Kind.SOURCE) {
                @Override
                public StringWriter openWriter() {
                    return output;
                }
            };
        });
        Invocation getFiler = (method, arguments) -> method.equals("getFiler") ? filer : null;
        ProcessingEnvironment environment = (ProcessingEnvironment) proxy(ProcessingEnvironment.class, getFiler);
        MarkerProcessor processor = new MarkerProcessor();
        processor.init(environment);
        return processor;
    }

    private static RoundEnvironment round(boolean processingOver) {
        Invocation processingState = (method, arguments) -> method.equals("processingOver") ? processingOver : Set.of();
        return (RoundEnvironment) proxy(RoundEnvironment.class, processingState);
    }

    private static TypeElement typeElement() {
        return (TypeElement) proxy(TypeElement.class, (method, arguments) -> null);
    }

    private static Object proxy(Class<?> type, Invocation invocation) {
        InvocationHandler handler = (instance, method, arguments) -> invocation.call(method.getName(), arguments);
        return java.lang.reflect.Proxy.newProxyInstance(type.getClassLoader(), new Class<?>[]{type}, handler);
    }

    @FunctionalInterface
    private interface Invocation {
        Object call(String method, Object[] arguments) throws Exception;
    }
}
