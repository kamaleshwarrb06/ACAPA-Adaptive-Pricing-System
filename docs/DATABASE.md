# PostgreSQL setup

Apply `database/schema.sql` to an empty PostgreSQL database, then load `database/seed_demo.sql`. The schema includes:

- `products`, `inventory`, `orders`, `demand_metrics`, and `delivery_metrics` for the operational product state.
- `change_log` for before/after JSONB records, changed-field diffs, and event timestamps.
- `acapa_feedback_ledger` for prediction records and later feedback evaluation.

Each monitored operational table has an AFTER INSERT/UPDATE/DELETE trigger. The trigger inserts into `change_log`, then calls `pg_notify` on `acapa_transition` with a JSON payload containing the new `change_id`. PostgreSQL delivers the notification after the surrounding transaction commits. The worker then reads the full change-log row.

Use the connection values from your local `.env`. The repository does not contain a production database dump or a real password.
