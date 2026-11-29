module dev.praml.fixtures.brokenprocessor {
    requires transitive java.compiler;

    exports dev.praml.fixture.brokenprocessor;
    provides javax.annotation.processing.Processor with dev.praml.fixture.brokenprocessor.BrokenProcessor;
}
