# Source modules

The core source modules implement vector construction, conflict classification, temporal decay, stability scoring, transaction-to-gradient conversion, rolling stream aggregation, operational constraints, control-effect vectors, event freshness, dual-angle conflict evaluation, the bounded envelope, and a PostgreSQL notification listener.

The optional prediction/feedback worker modules write prediction records to `acapa_feedback_ledger`, resolve matured predictions against subsequent observations, and summarize the stored evaluation results. They are separate from the FastAPI inference path. Configure the repository `.env` before running them.
