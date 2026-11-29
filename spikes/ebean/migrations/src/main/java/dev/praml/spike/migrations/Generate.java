package dev.praml.spike.migrations;

import io.ebean.annotation.Platform;
import io.ebean.config.DatabaseConfig;
import io.ebean.dbmigration.DbMigration;

public class Generate {
    public static void main(String[] args) throws Exception {
        if (args.length > 2 || args.length == 0 || !(args[0].equals("1") || args[0].equals("2"))) {
            throw new IllegalArgumentException("Expected model version 1 or 2 and optional existing resources directory");
        }
        DatabaseConfig config = new DatabaseConfig();
        config.setName("migration");
        config.setDbOffline(true);
        config.setDatabasePlatformName("postgres");
        config.setRegister(false);
        config.setDefaultServer(false);
        config.setDisableClasspathSearch(true);
        config.addClass(args[0].equals("1") ? CustomerV1.class : CustomerV2.class);
        DbMigration migration = DbMigration.create();
        if (args.length == 2) {
            migration.setPathToResources(args[1]);
        }
        migration.setServer(config.build());
        migration.addPlatform(Platform.POSTGRES);
        migration.addPlatform(Platform.SQLITE);
        migration.setVersion(args[0] + ".0");
        migration.setName(args[0].equals("1") ? "initial" : "add_email");
        migration.generateMigration();
    }
}
