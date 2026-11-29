package dev.praml.spike.ebean;

import dev.praml.spike.ebean.query.QCustomer;
import io.ebean.Database;
import io.ebean.Transaction;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.sqlite.SQLiteDataSource;

import java.nio.file.Path;
import java.sql.Connection;
import java.sql.Statement;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;

class CustomerTest {
    @TempDir
    Path directory;
    private Database database;

    @BeforeEach
    void setup() throws Exception {
        SQLiteDataSource dataSource = new SQLiteDataSource();
        dataSource.setUrl("jdbc:sqlite:" + directory.resolve("test.db"));
        try (Connection connection = dataSource.getConnection(); Statement statement = connection.createStatement()) {
            statement.execute("create table customer (id integer primary key autoincrement, name varchar(255) not null)");
        }
        database = Database.builder()
                .name("fixture")
                .dataSource(dataSource)
                .addClass(Customer.class)
                .register(false)
                .build();
    }

    @AfterEach
    void close() {
        if (database != null) {
            database.shutdown();
        }
    }

    @Test
    void crudAndTypedQuery() {
        Customer customer = new Customer("Ada");
        database.save(customer);
        assertNotNull(customer.getId());
        Customer loaded = database.find(Customer.class, customer.getId());
        assertEquals("Ada", loaded.getName());

        loaded.setName("Grace");
        database.update(loaded);
        assertEquals("Grace", new QCustomer(database).name.eq("Grace").findOne().getName());
        assertNull(new QCustomer(database).name.eq("Ada").findOne());

        database.delete(loaded);
        assertNull(database.find(Customer.class, customer.getId()));
    }

    @Test
    void constraintViolationDoesNotPersistRow() {
        assertThrows(RuntimeException.class, () -> database.save(new Customer(null)));
        assertEquals(0, new QCustomer(database).findCount());
    }

    @Test
    void transactionCommitAndRollback() {
        try (Transaction transaction = database.beginTransaction()) {
            database.save(new Customer("committed"));
            transaction.commit();
        }
        try (Transaction transaction = database.beginTransaction()) {
            database.save(new Customer("rolled back"));
            transaction.rollback();
        }
        assertEquals(1, new QCustomer(database).name.eq("committed").findCount());
        assertEquals(0, new QCustomer(database).name.eq("rolled back").findCount());
    }
}
