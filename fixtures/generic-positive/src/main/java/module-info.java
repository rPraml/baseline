module dev.praml.fixtures.generic {
    requires static lombok;
    requires static transitive org.jspecify;
    requires static dev.praml.fixtures.processor;

    exports dev.praml.fixture;
}
