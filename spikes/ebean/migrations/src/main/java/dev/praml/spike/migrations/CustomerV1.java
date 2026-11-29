package dev.praml.spike.migrations;

import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import jakarta.persistence.Column;

@Entity
@Table(name = "customer")
public class CustomerV1 {
    @Id
    long id;
    @Column(nullable = false)
    String name;
}
