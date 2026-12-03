-- ACAPA PostgreSQL schema
-- Run once against the target database before starting the API or workers.
-- Row-level triggers write every monitored change to change_log and publish
-- a committed notification on the acapa_transition channel.

BEGIN;

CREATE TABLE IF NOT EXISTS products (
    product_id SERIAL PRIMARY KEY,
    product_name VARCHAR(100) NOT NULL,
    current_price DECIMAL(10, 2) NOT NULL CHECK (current_price > 0),
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS inventory (
    product_id INTEGER PRIMARY KEY REFERENCES products(product_id),
    stock_quantity INTEGER NOT NULL CHECK (stock_quantity >= 0),
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS orders (
    order_id SERIAL PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(product_id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    order_status VARCHAR(30) NOT NULL,
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS demand_metrics (
    product_id INTEGER PRIMARY KEY REFERENCES products(product_id),
    demand_score DECIMAL(10, 4) NOT NULL,
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS delivery_metrics (
    product_id INTEGER PRIMARY KEY REFERENCES products(product_id),
    average_delay_minutes DECIMAL(10, 2) NOT NULL CHECK (average_delay_minutes >= 0),
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS change_log (
    change_id BIGSERIAL PRIMARY KEY,
    table_name VARCHAR(50) NOT NULL,
    operation_type VARCHAR(10) NOT NULL,
    record_id INTEGER NOT NULL,
    old_data JSONB,
    new_data JSONB,
    changed_at TIMESTAMP WITHOUT TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    changed_fields JSONB NOT NULL DEFAULT '{}'::JSONB,
    change_summary TEXT
);

-- Add the later change-log fields when upgrading a database created by an earlier script.
ALTER TABLE change_log
    ADD COLUMN IF NOT EXISTS changed_fields JSONB NOT NULL DEFAULT '{}'::JSONB,
    ADD COLUMN IF NOT EXISTS change_summary TEXT;

-- The prediction/feedback worker and the feedback-history API use this table.
CREATE TABLE IF NOT EXISTS acapa_feedback_ledger (
    ledger_id BIGSERIAL PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(product_id),
    predicted_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    target_at TIMESTAMP WITHOUT TIME ZONE,
    predicted_future_demand DECIMAL(12, 4) NOT NULL,
    actual_future_demand DECIMAL(12, 4),
    demand_error DECIMAL(12, 4),
    stockout_probability DECIMAL(10, 8) NOT NULL,
    actual_stockout BOOLEAN,
    stockout_correct BOOLEAN,
    predicted_delivery_delay DECIMAL(12, 4) NOT NULL,
    actual_delivery_delay DECIMAL(12, 4),
    delivery_error DECIMAL(12, 4),
    state_vector JSONB,
    prediction_vector JSONB,
    conflict_angle DECIMAL(10, 4),
    conflict_level VARCHAR(30),
    decay_weight DECIMAL(10, 8),
    conflict_reliability DECIMAL(10, 8),
    freshness DECIMAL(10, 8),
    prediction_certainty DECIMAL(10, 8),
    stability_score DECIMAL(10, 8),
    stability_band VARCHAR(30),
    feedback_status VARCHAR(20) NOT NULL DEFAULT 'PENDING',
    evaluated_at TIMESTAMP WITHOUT TIME ZONE,
    feedback_updated_at TIMESTAMP WITHOUT TIME ZONE
);

CREATE INDEX IF NOT EXISTS idx_change_log_changed_at
    ON change_log (changed_at DESC, change_id DESC);
CREATE INDEX IF NOT EXISTS idx_change_log_table_record
    ON change_log (table_name, record_id, change_id DESC);
CREATE INDEX IF NOT EXISTS idx_feedback_product_predicted
    ON acapa_feedback_ledger (product_id, predicted_at DESC);
CREATE INDEX IF NOT EXISTS idx_feedback_pending_target
    ON acapa_feedback_ledger (feedback_status, target_at);

CREATE OR REPLACE FUNCTION monitor_database_change()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    affected_record_id INTEGER;
    row_before JSONB;
    row_after JSONB;
    field_changes JSONB;
    field_list TEXT;
    summary_text TEXT;
    inserted_change_id BIGINT;
BEGIN
    IF TG_OP = 'INSERT' THEN
        row_before := NULL;
        row_after := TO_JSONB(NEW);
        IF TG_TABLE_NAME = 'orders' THEN
            affected_record_id := NEW.order_id;
        ELSE
            affected_record_id := NEW.product_id;
        END IF;

        SELECT COALESCE(
            JSONB_OBJECT_AGG(field_name, JSONB_BUILD_OBJECT('old', NULL, 'new', field_value)),
            '{}'::JSONB
        )
        INTO field_changes
        FROM JSONB_EACH(row_after) AS inserted_fields(field_name, field_value);
        summary_text := 'New record inserted';

    ELSIF TG_OP = 'UPDATE' THEN
        row_before := TO_JSONB(OLD);
        row_after := TO_JSONB(NEW);
        IF TG_TABLE_NAME = 'orders' THEN
            affected_record_id := NEW.order_id;
        ELSE
            affected_record_id := NEW.product_id;
        END IF;

        SELECT COALESCE(
            JSONB_OBJECT_AGG(
                old_fields.field_name,
                JSONB_BUILD_OBJECT('old', old_fields.field_value, 'new', new_fields.field_value)
            ),
            '{}'::JSONB
        )
        INTO field_changes
        FROM JSONB_EACH(row_before) AS old_fields(field_name, field_value)
        JOIN JSONB_EACH(row_after) AS new_fields(field_name, field_value)
          USING (field_name)
        WHERE old_fields.field_value IS DISTINCT FROM new_fields.field_value;

        SELECT STRING_AGG(changed_key, ', ' ORDER BY changed_key)
        INTO field_list
        FROM JSONB_OBJECT_KEYS(field_changes) AS changed_fields(changed_key);

        summary_text := CASE
            WHEN field_list IS NULL THEN 'No fields changed'
            ELSE 'Updated fields: ' || field_list
        END;

    ELSIF TG_OP = 'DELETE' THEN
        row_before := TO_JSONB(OLD);
        row_after := NULL;
        IF TG_TABLE_NAME = 'orders' THEN
            affected_record_id := OLD.order_id;
        ELSE
            affected_record_id := OLD.product_id;
        END IF;

        SELECT COALESCE(
            JSONB_OBJECT_AGG(field_name, JSONB_BUILD_OBJECT('old', field_value, 'new', NULL)),
            '{}'::JSONB
        )
        INTO field_changes
        FROM JSONB_EACH(row_before) AS deleted_fields(field_name, field_value);
        summary_text := 'Record deleted';

    ELSE
        RETURN NULL;
    END IF;

    INSERT INTO change_log (
        table_name, operation_type, record_id, old_data, new_data,
        changed_fields, change_summary
    )
    VALUES (
        TG_TABLE_NAME, TG_OP, affected_record_id, row_before, row_after,
        COALESCE(field_changes, '{}'::JSONB), summary_text
    )
    RETURNING change_id INTO inserted_change_id;

    -- PostgreSQL delivers NOTIFY after the transaction commits. The listener
    -- then reads the complete row from change_log using this change_id.
    PERFORM PG_NOTIFY(
        'acapa_transition',
        JSON_BUILD_OBJECT(
            'change_id', inserted_change_id,
            'table_name', TG_TABLE_NAME,
            'operation_type', TG_OP
        )::TEXT
    );

    IF TG_OP = 'DELETE' THEN
        RETURN OLD;
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS products_change_monitor ON products;
CREATE TRIGGER products_change_monitor
AFTER INSERT OR UPDATE OR DELETE ON products
FOR EACH ROW EXECUTE FUNCTION monitor_database_change();

DROP TRIGGER IF EXISTS inventory_change_monitor ON inventory;
CREATE TRIGGER inventory_change_monitor
AFTER INSERT OR UPDATE OR DELETE ON inventory
FOR EACH ROW EXECUTE FUNCTION monitor_database_change();

DROP TRIGGER IF EXISTS orders_change_monitor ON orders;
CREATE TRIGGER orders_change_monitor
AFTER INSERT OR UPDATE OR DELETE ON orders
FOR EACH ROW EXECUTE FUNCTION monitor_database_change();

DROP TRIGGER IF EXISTS demand_change_monitor ON demand_metrics;
CREATE TRIGGER demand_change_monitor
AFTER INSERT OR UPDATE OR DELETE ON demand_metrics
FOR EACH ROW EXECUTE FUNCTION monitor_database_change();

DROP TRIGGER IF EXISTS delivery_change_monitor ON delivery_metrics;
CREATE TRIGGER delivery_change_monitor
AFTER INSERT OR UPDATE OR DELETE ON delivery_metrics
FOR EACH ROW EXECUTE FUNCTION monitor_database_change();

COMMIT;
