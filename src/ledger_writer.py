import json
from datetime import timedelta

import psycopg2


# ============================================================
# ACAPA LEDGER WRITER
# ============================================================


# ============================================================
# 1. VECTOR -> JSON CONVERSION
# ============================================================

def vector_to_json(vector):

    if vector is None:
        return None

    if hasattr(vector, "tolist"):
        vector = vector.tolist()

    return json.dumps(vector)


# ============================================================
# 2. WRITE USING AN EXISTING CONNECTION
# ============================================================
#
# This is the optimized path used by AsyncLedgerWriter.
#
# The connection remains open across many ledger writes.
# ============================================================

def write_ledger_entry_with_connection(
    result,
    conn,
    cursor=None,
    commit=True
):

    own_cursor = False

    if cursor is None:
        cursor = conn.cursor()
        own_cursor = True

    predicted_at = result["predicted_at"]

    target_at = (
        predicted_at
        +
        timedelta(hours=1)
    )

    state_vector_json = vector_to_json(
        result.get("state_vector")
    )

    prediction_vector_json = vector_to_json(
        result.get("prediction_vector")
    )

    try:

        cursor.execute(
            """
            INSERT INTO acapa_feedback_ledger
            (
                product_id,

                predicted_at,
                target_at,

                predicted_future_demand,
                stockout_probability,
                predicted_delivery_delay,

                state_vector,
                prediction_vector,

                conflict_angle,
                conflict_level,

                decay_weight,

                conflict_reliability,
                freshness,
                prediction_certainty,

                stability_score,
                stability_band,

                feedback_status
            )
            VALUES
            (
                %s,
                %s,
                %s,

                %s,
                %s,
                %s,

                %s::jsonb,
                %s::jsonb,

                %s,
                %s,

                %s,

                %s,
                %s,
                %s,

                %s,
                %s,

                'PENDING'
            );
            """,
            (
                result["product_id"],

                predicted_at,
                target_at,

                result["predicted_future_demand"],
                result["stockout_probability"],
                result["predicted_delivery_delay"],

                state_vector_json,
                prediction_vector_json,

                result["conflict_angle"],
                result["conflict_level"],

                result["decay_weight"],

                result["conflict_reliability"],
                result["freshness"],
                result["prediction_certainty"],

                result["stability_score"],
                result["stability_band"]
            )
        )

        if commit:
            conn.commit()

    except Exception:

        conn.rollback()

        raise

    finally:

        if own_cursor:
            cursor.close()


# ============================================================
# 3. LEGACY / SYNCHRONOUS WRITE FUNCTION
# ============================================================
#
# Kept for compatibility.
#
# Other scripts can still call:
#
# write_ledger_entry(result, db_config)
#
# This function opens and closes its own connection.
#
# The async production writer will NOT use this path.
# ============================================================

def write_ledger_entry(
    result,
    db_config
):

    conn = None
    cursor = None

    try:

        conn = psycopg2.connect(
            **db_config
        )

        cursor = conn.cursor()

        write_ledger_entry_with_connection(
            result=result,
            conn=conn,
            cursor=cursor,
            commit=True
        )

    finally:

        if cursor is not None:
            cursor.close()

        if conn is not None:
            conn.close()