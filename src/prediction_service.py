import os
import joblib
import pandas as pd
import psycopg2

from xgboost import (
    XGBRegressor,
    XGBClassifier
)

from vector_engine import (
    build_state_vector,
    build_prediction_vector
)

from conflict_detector import (
    calculate_angle,
    classify_conflict
)

from temporal_decay import (
    calculate_decay_weight
)

from stability_engine import (
    calculate_stability
)

from async_ledger import (
    AsyncLedgerWriter
)


# =================================================
# 1. PROJECT PATHS
# =================================================

BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

MODEL_DIR = os.path.join(
    BASE_DIR,
    "models"
)


# =================================================
# 2. DATABASE CONFIGURATION
# =================================================
#
# Replace these with your real PostgreSQL details
# =================================================

DB_CONFIG = {

    "host": "localhost",

    "database": "ACAPA_DB",

    "user": "postgres",

    "password": os.getenv("DB_PASSWORD") or os.getenv("ACAPA_DB_PASSWORD"),

    "port": os.getenv("DB_PORT", "5432")
}
if not DB_CONFIG["password"]:
    raise RuntimeError("Set DB_PASSWORD in the project .env file before starting the prediction service.")


# =================================================
# 3. START ASYNCHRONOUS LEDGER
# =================================================

ledger_writer = AsyncLedgerWriter(
    DB_CONFIG
)

ledger_writer.start()


# =================================================
# 4. LOAD FEATURE FILES
# =================================================

demand_features = joblib.load(
    os.path.join(
        MODEL_DIR,
        "acapa_demand_features.pkl"
    )
)

stockout_features = joblib.load(
    os.path.join(
        MODEL_DIR,
        "acapa_stockout_features.pkl"
    )
)

stockout_threshold = joblib.load(
    os.path.join(
        MODEL_DIR,
        "acapa_stockout_threshold.pkl"
    )
)

delivery_features = joblib.load(
    os.path.join(
        MODEL_DIR,
        "acapa_delivery_features.pkl"
    )
)


# =================================================
# 5. LOAD XGBOOST MODELS
# =================================================

demand_model = XGBRegressor()

demand_model.load_model(
    os.path.join(
        MODEL_DIR,
        "acapa_demand_xgboost.json"
    )
)


stockout_model = XGBClassifier()

stockout_model.load_model(
    os.path.join(
        MODEL_DIR,
        "acapa_stockout_xgboost.json"
    )
)


delivery_model = XGBRegressor()

delivery_model.load_model(
    os.path.join(
        MODEL_DIR,
        "acapa_delivery_xgboost.json"
    )
)


print(
    "All ACAPA models loaded successfully."
)


# =================================================
# 6. CONNECT TO POSTGRESQL
# =================================================

conn = psycopg2.connect(

    host=DB_CONFIG["host"],

    database=DB_CONFIG["database"],

    user=DB_CONFIG["user"],

    password=DB_CONFIG["password"],

    port=DB_CONFIG["port"]
)


# =================================================
# 7. FETCH CURRENT PRODUCT STATE
# =================================================

query = """
SELECT

    p.product_id,

    p.current_price
        AS price,

    i.stock_quantity
        AS inventory,

    d.demand_score,

    COALESCE(
        SUM(
            CASE

                WHEN
                    o.order_status = 'CONFIRMED'

                    AND

                    o.created_at >=
                    CURRENT_TIMESTAMP
                    - INTERVAL '1 hour'

                THEN o.quantity

                ELSE 0

            END
        ),
        0
    )
    AS sales_quantity,

    dm.average_delay_minutes
        AS delivery_delay_minutes,

    EXTRACT(
        HOUR
        FROM CURRENT_TIMESTAMP
    )::INT
    AS hour,

    EXTRACT(
        DOW
        FROM CURRENT_TIMESTAMP
    )::INT
    AS day_of_week

FROM products p

JOIN inventory i
    ON p.product_id = i.product_id

JOIN demand_metrics d
    ON p.product_id = d.product_id

JOIN delivery_metrics dm
    ON p.product_id = dm.product_id

LEFT JOIN orders o
    ON p.product_id = o.product_id

GROUP BY

    p.product_id,

    p.current_price,

    i.stock_quantity,

    d.demand_score,

    dm.average_delay_minutes

ORDER BY
    p.product_id;
"""


cursor = conn.cursor()

cursor.execute(
    query
)

rows = cursor.fetchall()

columns = [
    desc[0]
    for desc
    in cursor.description
]

df = pd.DataFrame(
    rows,
    columns=columns
)


cursor.close()

conn.close()


# =================================================
# 8. CONVERT NUMERIC COLUMNS
# =================================================

numeric_columns = [

    "price",

    "inventory",

    "demand_score",

    "sales_quantity",

    "delivery_delay_minutes",

    "hour",

    "day_of_week"
]


df[numeric_columns] = (
    df[numeric_columns]
    .apply(pd.to_numeric)
)


print(
    "\nCurrent PostgreSQL State:"
)

print(df)


# =================================================
# 9. RUN ACAPA PREDICTIONS
# =================================================

prediction_results = []


for _, row in df.iterrows():


    # =============================================
    # 9.1 DEMAND PREDICTION
    # =============================================

    demand_input = pd.DataFrame(
        [
            row[
                demand_features
            ].to_dict()
        ]
    ).astype(float)


    predicted_demand = (
        demand_model.predict(
            demand_input
        )[0]
    )


    # =============================================
    # 9.2 STOCKOUT PREDICTION
    # =============================================

    stockout_input = pd.DataFrame(
        [
            row[
                stockout_features
            ].to_dict()
        ]
    ).astype(float)


    stockout_probability = (

        stockout_model
        .predict_proba(
            stockout_input
        )[0][1]
    )


    stockout_prediction = (

        stockout_probability
        >=
        stockout_threshold
    )


    # =============================================
    # 9.3 DELIVERY DELAY PREDICTION
    # =============================================

    delivery_input = pd.DataFrame(
        [
            row[
                delivery_features
            ].to_dict()
        ]
    ).astype(float)


    predicted_delivery_delay = (

        delivery_model.predict(
            delivery_input
        )[0]
    )


    # =============================================
    # 9.4 PREDICTION TIME
    # =============================================

    predicted_at = (
        pd.Timestamp.now()
    )


    # =============================================
    # 9.5 BUILD STATE VECTOR
    # =============================================

    state_vector = build_state_vector(

        demand_score=float(
            row["demand_score"]
        ),

        inventory=float(
            row["inventory"]
        ),

        delivery_delay_minutes=float(
            row[
                "delivery_delay_minutes"
            ]
        )
    )


    # =============================================
    # 9.6 BUILD PREDICTION VECTOR
    # =============================================

    prediction_vector = (
        build_prediction_vector(

            predicted_future_demand=float(
                predicted_demand
            ),

            stockout_probability=float(
                stockout_probability
            ),

            predicted_delivery_delay=float(
                predicted_delivery_delay
            )
        )
    )


    # =============================================
    # 9.7 CONFLICT DETECTION
    # =============================================

    conflict_angle = calculate_angle(

        state_vector,

        prediction_vector
    )


    conflict_level = classify_conflict(
        conflict_angle
    )


    # =============================================
    # 9.8 TEMPORAL DECAY
    # =============================================

    decay_weight = (
        calculate_decay_weight(

            predicted_at=predicted_at
        )
    )


    # =============================================
    # 9.9 STABILITY ENGINE
    # =============================================

    stability_result = (
        calculate_stability(

            conflict_angle=float(
                conflict_angle
            ),

            decay_weight=float(
                decay_weight
            ),

            stockout_probability=float(
                stockout_probability
            )
        )
    )


    conflict_reliability = (
        stability_result[
            "conflict_reliability"
        ]
    )


    freshness = (
        stability_result[
            "freshness"
        ]
    )


    prediction_certainty = (
        stability_result[
            "prediction_certainty"
        ]
    )


    stability_score = (
        stability_result[
            "stability_score"
        ]
    )


    stability_band = (
        stability_result[
            "stability_band"
        ]
    )


    # =============================================
    # 9.10 CREATE RESULT OBJECT
    # =============================================

    result = {

        "product_id":
            int(
                row["product_id"]
            ),

        "predicted_future_demand":
            float(
                predicted_demand
            ),

        "stockout_probability":
            float(
                stockout_probability
            ),

        "stockout_risk":
            bool(
                stockout_prediction
            ),

        "predicted_delivery_delay":
            float(
                predicted_delivery_delay
            ),

        "predicted_at":
            predicted_at,

        "state_vector":
            state_vector.tolist(),

        "prediction_vector":
            prediction_vector.tolist(),

        "conflict_angle":
            float(
                conflict_angle
            ),

        "conflict_level":
            conflict_level,

        "decay_weight":
            float(
                decay_weight
            ),

        "conflict_reliability":
            float(
                conflict_reliability
            ),

        "freshness":
            float(
                freshness
            ),

        "prediction_certainty":
            float(
                prediction_certainty
            ),

        "stability_score":
            float(
                stability_score
            ),

        "stability_band":
            stability_band
    }


    # =============================================
    # 9.11 STORE RESULT IN MEMORY
    # =============================================

    prediction_results.append(
        result
    )


    # =============================================
    # 9.12 SUBMIT TO ASYNC LEDGER QUEUE
    # =============================================
    #
    # The prediction service does NOT wait
    # for PostgreSQL INSERT here.
    #
    # The background worker performs the write.
    # =============================================

    ledger_writer.submit(
        result
    )


# =================================================
# 10. DISPLAY RESULTS
# =================================================

print(
    "\n"
    "========== ACAPA LIVE PREDICTIONS =========="
)


for result in prediction_results:

    print(
        "\n"
        "--------------------------------------------"
    )


    print(
        "Product ID:",
        result[
            "product_id"
        ]
    )


    print(
        "Predicted Future Demand:",
        round(
            result[
                "predicted_future_demand"
            ],
            2
        )
    )


    print(
        "Stockout Probability:",
        round(
            result[
                "stockout_probability"
            ]
            * 100,
            2
        ),
        "%"
    )


    print(
        "Stockout Risk:",
        result[
            "stockout_risk"
        ]
    )


    print(
        "Predicted Delivery Delay:",
        round(
            result[
                "predicted_delivery_delay"
            ],
            2
        ),
        "minutes"
    )


    print(
        "Prediction Time:",
        result[
            "predicted_at"
        ]
    )


    print(
        "State Vector:",
        [
            round(x, 4)
            for x
            in result[
                "state_vector"
            ]
        ]
    )


    print(
        "Prediction Vector:",
        [
            round(x, 4)
            for x
            in result[
                "prediction_vector"
            ]
        ]
    )


    print(
        "Conflict Angle:",
        round(
            result[
                "conflict_angle"
            ],
            2
        ),
        "degrees"
    )


    print(
        "Conflict Level:",
        result[
            "conflict_level"
        ]
    )


    print(
        "Temporal Decay Weight:",
        round(
            result[
                "decay_weight"
            ],
            4
        )
    )


    print(
        "Conflict Reliability:",
        round(
            result[
                "conflict_reliability"
            ],
            4
        )
    )


    print(
        "Freshness:",
        round(
            result[
                "freshness"
            ],
            4
        )
    )


    print(
        "Prediction Certainty:",
        round(
            result[
                "prediction_certainty"
            ],
            4
        )
    )


    print(
        "Stability Score:",
        round(
            result[
                "stability_score"
            ],
            4
        )
    )


    print(
        "Stability Band:",
        result[
            "stability_band"
        ]
    )


print(
    "\n============================================"
)

print(
    "ACAPA prediction cycle completed."
)


# =================================================
# 11. SAFE SHUTDOWN OF ASYNC LEDGER
# =================================================
#
# Waits only at final program shutdown so queued
# ledger entries are not lost.
#
# Prediction generation itself remains decoupled
# from individual PostgreSQL ledger INSERTs.
# =================================================

ledger_writer.stop()