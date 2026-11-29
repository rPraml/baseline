package dev.praml.baseline.nullness;

import com.sun.source.tree.ClassTree;
import com.sun.source.tree.MethodTree;
import com.sun.source.util.TreePath;
import com.sun.source.util.TreePathScanner;
import com.sun.source.util.Trees;
import java.util.Set;
import javax.annotation.processing.AbstractProcessor;
import javax.annotation.processing.RoundEnvironment;
import javax.annotation.processing.SupportedAnnotationTypes;
import javax.lang.model.SourceVersion;
import javax.lang.model.element.AnnotationMirror;
import javax.lang.model.element.Element;
import javax.lang.model.element.PackageElement;
import javax.lang.model.element.TypeElement;
import javax.tools.Diagnostic;

/** Enforces explicit JSpecify coverage in the source files compiled with this processor. */
@SupportedAnnotationTypes("*")
public final class NullMarkedProcessor extends AbstractProcessor {
    private static final String MARKED = "org.jspecify.annotations.NullMarked";
    private static final String UNMARKED = "org.jspecify.annotations.NullUnmarked";

    @Override
    public SourceVersion getSupportedSourceVersion() {
        return SourceVersion.latestSupported();
    }

    @Override
    public boolean process(Set<? extends TypeElement> annotations, RoundEnvironment round) {
        Trees trees = Trees.instance(processingEnv);
        for (Element root : round.getRootElements()) {
            PackageElement pkg = processingEnv.getElementUtils().getPackageOf(root);
            if (pkg != null && has(pkg, UNMARKED)) {
                error(pkg, "JSpecify @NullUnmarked is forbidden in production");
            }
            if (!(root instanceof TypeElement)) {
                continue;
            }
            TreePath path = trees.getPath(root);
            if (path == null) {
                error(root, "Cannot inspect source tree for nullness coverage");
                continue;
            }
            new TreePathScanner<Void, Boolean>() {
                @Override
                public Void visitClass(ClassTree tree, Boolean covered) {
                    Element element = trees.getElement(getCurrentPath());
                    if (element == null) {
                        trees.printMessage(Diagnostic.Kind.ERROR, "Cannot resolve class for nullness coverage", tree, path.getCompilationUnit());
                        return null;
                    }
                    if (has(element, UNMARKED)) {
                        error(element, "JSpecify @NullUnmarked is forbidden in production");
                    }
                    boolean marked = covered || has(element, MARKED);
                    if (!marked) {
                        error(element, "Production type is not covered by JSpecify @NullMarked");
                    }
                    return super.visitClass(tree, marked);
                }

                @Override
                public Void visitMethod(MethodTree tree, Boolean covered) {
                    Element element = trees.getElement(getCurrentPath());
                    if (element == null) {
                        trees.printMessage(Diagnostic.Kind.ERROR, "Cannot resolve method for nullness coverage", tree, path.getCompilationUnit());
                        return null;
                    }
                    if (has(element, UNMARKED)) {
                        error(element, "JSpecify @NullUnmarked is forbidden in production");
                    }
                    return super.visitMethod(tree, covered || has(element, MARKED));
                }
            }.scan(path, has(pkg, MARKED));
        }
        return false;
    }

    private static boolean has(Element element, String name) {
        for (AnnotationMirror annotation : element.getAnnotationMirrors()) {
            if (annotation.getAnnotationType().asElement() instanceof TypeElement type
                    && type.getQualifiedName().contentEquals(name)) {
                return true;
            }
        }
        return false;
    }

    private void error(Element element, String message) {
        processingEnv.getMessager().printMessage(Diagnostic.Kind.ERROR, message, element);
    }
}
