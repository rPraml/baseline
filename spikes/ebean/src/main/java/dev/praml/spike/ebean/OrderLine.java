package dev.praml.spike.ebean;

import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;

@Entity
@Table(name = "order_line")
public class OrderLine {
    @Id
    private Long id;
    @ManyToOne(optional = false)
    @JoinColumn(name = "order_id", nullable = false)
    private OrderRecord order;
    private String product;

    public OrderLine(OrderRecord order, String product) {
        this.order = order;
        this.product = product;
    }

    public String getProduct() {
        return product;
    }
}
