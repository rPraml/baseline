module dev.praml.fixtures.processor {
    requires transitive java.compiler;

    exports dev.praml.fixture.processor;
    provides javax.annotation.processing.Processor with dev.praml.fixture.processor.MarkerProcessor;
}
