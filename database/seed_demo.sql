-- Minimal demonstration records for a fresh ACAPA database.
-- Run after schema.sql. The monitored-row triggers will append these inserts
-- to change_log; notifications are delivered only if a listener is connected.

BEGIN;

INSERT INTO products (product_id, product_name, current_price) VALUES
    (1, 'Smartphone', 25000.00),
    (2, 'Laptop', 65000.00),
    (3, 'Headphones', 5000.00)
ON CONFLICT (product_id) DO NOTHING;

INSERT INTO inventory (product_id, stock_quantity) VALUES
    (1, 100), (2, 50), (3, 200)
ON CONFLICT (product_id) DO NOTHING;

INSERT INTO demand_metrics (product_id, demand_score) VALUES
    (1, 50), (2, 30), (3, 20)
ON CONFLICT (product_id) DO NOTHING;

INSERT INTO delivery_metrics (product_id, average_delay_minutes) VALUES
    (1, 20), (2, 15), (3, 10)
ON CONFLICT (product_id) DO NOTHING;

SELECT SETVAL(
    PG_GET_SERIAL_SEQUENCE('products', 'product_id'),
    GREATEST(COALESCE((SELECT MAX(product_id) FROM products), 1), 1),
    TRUE
);

COMMIT;
