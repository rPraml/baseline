// Spring Boot/Framework publish stable Automatic-Module-Name entries, not explicit descriptors.
// Permit only this inherent diagnostic; retain all other lint categories and -Werror.
@SuppressWarnings("requires-automatic")
module dev.praml.fixtures.boot {
    requires spring.boot;
    requires spring.boot.autoconfigure;
    requires spring.context;
    requires spring.beans;

    // BeanUtils instantiates this unexported application class; removing this open fails startup.
    opens dev.praml.boot to spring.beans;
}
