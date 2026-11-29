package dev.praml.spike.migrations;

import io.ebean.migration.MigrationConfig;
import io.ebean.migration.MigrationRunner;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

import java.net.URLClassLoader;
import java.nio.file.Files;
import java.nio.file.Path;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

class MigrationTest {
    @TempDir
    Path temp;

    @Test
    void sqliteFreshAndUpgrade() throws Exception {
        try (Connection connection = DriverManager.getConnection("jdbc:sqlite:" + temp.resolve("test.db"))) {
            exercise(connection, "sqlite");
        }
    }

    @Test
    void postgresFreshAndUpgrade() throws Exception {
        String url = System.getenv("MIGRATION_PG_URL");
        if (url == null || url.isBlank()) {
            throw new IllegalStateException("Set MIGRATION_PG_URL, MIGRATION_PG_USER and MIGRATION_PG_PASSWORD");
        }
        String schema = "migration_" + UUID.randomUUID().toString().replace("-", "");
        try (Connection connection = DriverManager.getConnection(url, System.getenv("MIGRATION_PG_USER"),
                System.getenv("MIGRATION_PG_PASSWORD")); Statement statement = connection.createStatement()) {
            statement.execute("create schema " + schema);
            try {
                statement.execute("set search_path to " + schema);
                exercise(connection, "postgres");
            } finally {
                statement.execute("drop schema " + schema + " cascade");
            }
        }
    }

    private void exercise(Connection connection, String platform) throws Exception {
        // Fresh install of V1, then a real upgrade over an existing row.
        run(connection, platform, false);
        try (Statement sql = connection.createStatement()) {
            sql.executeUpdate("insert into customer (id, name) values (7, 'Ada')");
            assertThrows(SQLException.class, () -> sql.executeUpdate("insert into customer (id, name) values (8, null)"));
        }
        run(connection, platform, true);
        run(connection, platform, true); // applied migrations must not be applied twice
        assertThrows(RuntimeException.class, () -> run(connection, platform, true, true));
        connection.setAutoCommit(true);
        try (Statement sql = connection.createStatement();
                ResultSet rows = sql.executeQuery("select id, name, email from customer")) {
            assertTrue(rows.next());
            assertEquals(7, rows.getLong(1));
            assertEquals("Ada", rows.getString(2));
            assertEquals(null, rows.getString(3));
            assertFalse(rows.next());
        }
        try (Statement sql = connection.createStatement()) {
            sql.executeUpdate("update customer set email = 'ada@example.test' where id = 7");
        }
        // Fresh installation on a distinct empty database/schema is exercised below by clearing tables.
        try (Statement sql = connection.createStatement()) {
            sql.execute("drop table customer");
            sql.execute("drop table db_migration");
        }
        run(connection, platform, true);
        try (Statement sql = connection.createStatement()) {
            sql.executeUpdate("insert into customer (id, name, email) values (9, 'Grace', 'grace@example.test')");
            try (ResultSet rows = sql.executeQuery("select email from customer where id = 9")) {
                assertTrue(rows.next());
                assertEquals("grace@example.test", rows.getString(1));
            }
        }
    }

    private void run(Connection connection, String platform, boolean includeV2) throws Exception {
        run(connection, platform, includeV2, false);
    }

    private void run(Connection connection, String platform, boolean includeV2, boolean corrupt) throws Exception {
        Path root = Files.createTempDirectory(temp, "resources");
        Path migration = root.resolve("staged/" + platform);
        Files.createDirectories(migration);
        Path source = Path.of("src/main/resources/dbmigration", platform);
        Files.copy(source.resolve("1.0__initial.sql"), migration.resolve("1.0__initial.sql"));
        if (corrupt) {
            Files.writeString(migration.resolve("1.0__initial.sql"), "\n-- modified after application\n",
                    java.nio.file.StandardOpenOption.APPEND);
        }
        if (includeV2) {
            Files.copy(source.resolve("2.0__add_email.sql"), migration.resolve("2.0__add_email.sql"));
        }
        try (URLClassLoader loader = new URLClassLoader(new java.net.URL[]{root.toUri().toURL()}, getClass().getClassLoader())) {
            MigrationConfig config = new MigrationConfig();
            config.setClassLoader(loader);
            config.setMigrationPath("staged");
            config.setPlatform(platform);
            Connection borrowed = (Connection) java.lang.reflect.Proxy.newProxyInstance(
                    Connection.class.getClassLoader(), new Class<?>[]{Connection.class}, (proxy, method, args) -> {
                        if (method.getName().equals("close")) {
                            return null;
                        }
                        try {
                            return method.invoke(connection, args);
                        } catch (java.lang.reflect.InvocationTargetException e) {
                            throw e.getCause();
                        }
                    });
            new MigrationRunner(config).run(borrowed);
            connection.setAutoCommit(true);
        }
    }
}
