package dev.praml.spike.ebean;

import jakarta.persistence.CascadeType;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.OneToMany;
import jakarta.persistence.Table;
import java.util.ArrayList;
import java.util.List;

@Entity
@Table(name = "orders")
public class OrderRecord {
    @Id
    private Long id;
    private String description;
    private String reference;
    @OneToMany(mappedBy = "order", cascade = CascadeType.ALL)
    private List<OrderLine> lines = new ArrayList<>();

    public OrderRecord(String description, String reference) {
        this.description = description;
        this.reference = reference;
    }

    public Long getId() {
        return id;
    }

    public String getDescription() {
        return description;
    }

    public void setDescription(String description) {
        this.description = description;
    }

    public String getReference() {
        return reference;
    }

    public List<OrderLine> getLines() {
        return lines;
    }

    public void addLine(String product) {
        lines.add(new OrderLine(this, product));
    }
}
