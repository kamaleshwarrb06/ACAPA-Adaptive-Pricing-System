import os
from dotenv import load_dotenv
import pandas as pd
import psycopg2
import numpy as np



PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

# =================================================
# 1. DATABASE CONFIGURATION
# =================================================

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "database": os.getenv("DB_NAME", "ACAPA_DB"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD"),
    "port": os.getenv("DB_PORT", "5432"),
}
if not DB_CONFIG["password"]:
    raise RuntimeError("Set DB_PASSWORD in the project .env file before accessing PostgreSQL.")


# =================================================
# 2. DATABASE CONNECTION
# =================================================

def get_connection():

    return psycopg2.connect(
        host=DB_CONFIG["host"],
        database=DB_CONFIG["database"],
        user=DB_CONFIG["user"],
        password=DB_CONFIG["password"],
        port=DB_CONFIG["port"]
    )


# =================================================
# 3. LOAD EVALUATED FEEDBACK
# =================================================

def load_feedback():

    conn = get_connection()

    query = """
    SELECT
        ledger_id,
        product_id,
        predicted_at,
        target_at,

        predicted_future_demand,
        actual_future_demand,
        demand_error,

        stockout_probability,
        actual_stockout,
        stockout_correct,

        predicted_delivery_delay,
        actual_delivery_delay,
        delivery_error,

        conflict_angle,
        conflict_level,

        stability_score,
        stability_band,

        feedback_status

    FROM acapa_feedback_ledger

    WHERE
        feedback_status = 'EVALUATED'

        AND actual_future_demand IS NOT NULL

        AND actual_delivery_delay IS NOT NULL

        AND actual_stockout IS NOT NULL

    ORDER BY
        predicted_at;
    """

    cursor = conn.cursor()

    cursor.execute(query)

    rows = cursor.fetchall()

    columns = [
        desc[0]
        for desc in cursor.description
    ]

    cursor.close()
    conn.close()

    return pd.DataFrame(
        rows,
        columns=columns
    )


# =================================================
# 4. SAFE MEAN
# =================================================

def safe_mean(series):

    if len(series) == 0:
        return np.nan

    return float(
        series.mean()
    )


# =================================================
# 5. CALCULATE OVERALL METRICS
# =================================================

def calculate_overall_metrics(df):

    demand_mae = safe_mean(
        df["demand_error"]
    )

    delivery_mae = safe_mean(
        df["delivery_error"]
    )

    stockout_accuracy = (
        df["stockout_correct"]
        .astype(float)
        .mean()
        * 100.0
    )

    return {
        "records": len(df),
        "demand_mae": demand_mae,
        "delivery_mae": delivery_mae,
        "stockout_accuracy": stockout_accuracy
    }


# =================================================
# 6. STABILITY-BAND ANALYSIS
# =================================================

def stability_analysis(df):

    results = []

    band_order = [
        "SAFE",
        "CAUTION",
        "UNSTABLE"
    ]

    for band in band_order:

        subset = df[
            df["stability_band"] == band
        ]

        if subset.empty:
            continue

        results.append({

            "stability_band":
                band,

            "records":
                len(subset),

            "mean_stability_score":
                safe_mean(
                    subset[
                        "stability_score"
                    ]
                ),

            "demand_mae":
                safe_mean(
                    subset[
                        "demand_error"
                    ]
                ),

            "delivery_mae":
                safe_mean(
                    subset[
                        "delivery_error"
                    ]
                ),

            "stockout_accuracy_percent":
                safe_mean(
                    subset[
                        "stockout_correct"
                    ].astype(float)
                )
                * 100.0
        })

    return pd.DataFrame(
        results
    )


# =================================================
# 7. CONFLICT-LEVEL ANALYSIS
# =================================================

def conflict_analysis(df):

    results = []

    conflict_order = [
        "ALIGNED",
        "PARTIAL_CONFLICT",
        "STRONG_CONFLICT"
    ]

    for level in conflict_order:

        subset = df[
            df["conflict_level"] == level
        ]

        if subset.empty:
            continue

        results.append({

            "conflict_level":
                level,

            "records":
                len(subset),

            "mean_conflict_angle":
                safe_mean(
                    subset[
                        "conflict_angle"
                    ]
                ),

            "demand_mae":
                safe_mean(
                    subset[
                        "demand_error"
                    ]
                ),

            "delivery_mae":
                safe_mean(
                    subset[
                        "delivery_error"
                    ]
                ),

            "stockout_accuracy_percent":
                safe_mean(
                    subset[
                        "stockout_correct"
                    ].astype(float)
                )
                * 100.0
        })

    return pd.DataFrame(
        results
    )


# =================================================
# 8. PRODUCT-LEVEL ANALYSIS
# =================================================

def product_analysis(df):

    results = []

    for product_id in sorted(
        df["product_id"].unique()
    ):

        subset = df[
            df["product_id"]
            == product_id
        ]

        results.append({

            "product_id":
                int(product_id),

            "records":
                len(subset),

            "demand_mae":
                safe_mean(
                    subset[
                        "demand_error"
                    ]
                ),

            "delivery_mae":
                safe_mean(
                    subset[
                        "delivery_error"
                    ]
                ),

            "stockout_accuracy_percent":
                safe_mean(
                    subset[
                        "stockout_correct"
                    ].astype(float)
                )
                * 100.0,

            "mean_conflict_angle":
                safe_mean(
                    subset[
                        "conflict_angle"
                    ]
                ),

            "mean_stability_score":
                safe_mean(
                    subset[
                        "stability_score"
                    ]
                )
        })

    return pd.DataFrame(
        results
    )


# =================================================
# 9. CORRELATION ANALYSIS
# =================================================
#
# We test whether larger conflict angles are
# associated with larger prediction errors.
#
# This is useful evidence for the conflict detector,
# but correlation alone does NOT prove causation.
# =================================================

def correlation_analysis(df):

    demand_correlation = (
        df[
            [
                "conflict_angle",
                "demand_error"
            ]
        ]
        .corr()
        .iloc[0, 1]
    )

    delivery_correlation = (
        df[
            [
                "conflict_angle",
                "delivery_error"
            ]
        ]
        .corr()
        .iloc[0, 1]
    )

    stability_demand_correlation = (
        df[
            [
                "stability_score",
                "demand_error"
            ]
        ]
        .corr()
        .iloc[0, 1]
    )

    stability_delivery_correlation = (
        df[
            [
                "stability_score",
                "delivery_error"
            ]
        ]
        .corr()
        .iloc[0, 1]
    )

    return {
        "conflict_vs_demand_error":
            demand_correlation,

        "conflict_vs_delivery_error":
            delivery_correlation,

        "stability_vs_demand_error":
            stability_demand_correlation,

        "stability_vs_delivery_error":
            stability_delivery_correlation
    }


# =================================================
# 10. MAIN EVALUATOR
# =================================================

def run_accuracy_evaluation():

    print(
        "\n============================================"
    )

    print(
        "ACAPA FUTURE-OUTCOME ACCURACY EVALUATION"
    )

    print(
        "============================================"
    )

    df = load_feedback()


    # =============================================
    # CHECK DATA
    # =============================================

    if df.empty:

        print(
            "\nNo EVALUATED feedback records found."
        )

        print(
            "Allow predictions to mature and let "
            "feedback_resolver evaluate them first."
        )

        return


    # Convert numeric columns explicitly

    numeric_columns = [

        "predicted_future_demand",
        "actual_future_demand",
        "demand_error",

        "stockout_probability",

        "predicted_delivery_delay",
        "actual_delivery_delay",
        "delivery_error",

        "conflict_angle",
        "stability_score"
    ]


    df[numeric_columns] = (
        df[numeric_columns]
        .apply(
            pd.to_numeric,
            errors="coerce"
        )
    )


    print(
        "\nEvaluated records:",
        len(df)
    )


    # =============================================
    # OVERALL METRICS
    # =============================================

    overall = (
        calculate_overall_metrics(
            df
        )
    )


    print(
        "\n============================================"
    )

    print(
        "OVERALL PREDICTION PERFORMANCE"
    )

    print(
        "============================================"
    )


    print(
        "Records:",
        overall[
            "records"
        ]
    )


    print(
        "Demand MAE:",
        round(
            overall[
                "demand_mae"
            ],
            4
        )
    )


    print(
        "Delivery MAE:",
        round(
            overall[
                "delivery_mae"
            ],
            4
        )
    )


    print(
        "Stockout Accuracy:",
        round(
            overall[
                "stockout_accuracy"
            ],
            2
        ),
        "%"
    )


    # =============================================
    # STABILITY ANALYSIS
    # =============================================

    stability_df = (
        stability_analysis(
            df
        )
    )


    print(
        "\n============================================"
    )

    print(
        "ERROR BY STABILITY BAND"
    )

    print(
        "============================================"
    )


    if not stability_df.empty:

        print(
            stability_df.to_string(
                index=False
            )
        )


    # =============================================
    # CONFLICT ANALYSIS
    # =============================================

    conflict_df = (
        conflict_analysis(
            df
        )
    )


    print(
        "\n============================================"
    )

    print(
        "ERROR BY CONFLICT LEVEL"
    )

    print(
        "============================================"
    )


    if not conflict_df.empty:

        print(
            conflict_df.to_string(
                index=False
            )
        )


    # =============================================
    # PRODUCT ANALYSIS
    # =============================================

    product_df = (
        product_analysis(
            df
        )
    )


    print(
        "\n============================================"
    )

    print(
        "PRODUCT-LEVEL PERFORMANCE"
    )

    print(
        "============================================"
    )


    print(
        product_df.to_string(
            index=False
        )
    )


    # =============================================
    # CORRELATION
    # =============================================

    correlations = (
        correlation_analysis(
            df
        )
    )


    print(
        "\n============================================"
    )

    print(
        "CONFLICT / STABILITY CORRELATIONS"
    )

    print(
        "============================================"
    )


    for metric, value in (
        correlations.items()
    ):

        if pd.isna(value):

            print(
                metric,
                ": insufficient variation"
            )

        else:

            print(
                metric,
                ":",
                round(
                    float(value),
                    4
                )
            )


    # =============================================
    # IMPORTANT INTERPRETATION
    # =============================================

    print(
        "\n============================================"
    )

    print(
        "INTERPRETATION GUIDE"
    )

    print(
        "============================================"
    )


    print(
        """
Positive conflict/error correlation:
Higher conflict tends to accompany higher error.

Negative stability/error correlation:
Higher stability tends to accompany lower error.

If SAFE rows have lower error than UNSTABLE rows,
that supports the usefulness of ACAPA's stability
gate.

These measurements show association only.
They do not by themselves prove causation or
generalize beyond the collected experiment data.
"""
    )


    print(
        "Accuracy evaluation completed successfully."
    )


# =================================================
# 11. PROGRAM ENTRY POINT
# =================================================

if __name__ == "__main__":

    run_accuracy_evaluation()
