package dev.praml.fixture.processor;

import java.io.IOException;
import java.io.Writer;
import java.util.Set;
import javax.annotation.processing.AbstractProcessor;
import javax.annotation.processing.RoundEnvironment;
import javax.annotation.processing.SupportedAnnotationTypes;
import javax.annotation.processing.SupportedSourceVersion;
import javax.lang.model.SourceVersion;
import javax.lang.model.element.TypeElement;
import javax.tools.JavaFileObject;

@SupportedAnnotationTypes("dev.praml.fixture.processor.GenerateMarker")
@SupportedSourceVersion(SourceVersion.RELEASE_25)
public final class MarkerProcessor extends AbstractProcessor {

    public MarkerProcessor() {
    }

    @Override
    public boolean process(Set<? extends TypeElement> annotations, RoundEnvironment roundEnvironment) {
        if (roundEnvironment.processingOver() || annotations.isEmpty()) {
            return false;
        }
        try {
            JavaFileObject generated = processingEnv.getFiler().createSourceFile("dev.praml.fixture.GeneratedMarker");
            try (Writer writer = generated.openWriter()) {
                String blank = System.lineSeparator();
                writer.write("package dev.praml.fixture;\n");
                writer.write(blank);
                writer.write("public final class GeneratedMarker {\n");
                writer.write(blank);
                writer.write("    private GeneratedMarker() {\n    }\n");
                writer.write(blank);
                writer.write("    public static String value() {\n        return \"generated\";\n    }\n}\n");
            }
        } catch (IOException exception) {
            throw new IllegalStateException("Cannot generate marker fixture", exception);
        }
        return false;
    }
}
