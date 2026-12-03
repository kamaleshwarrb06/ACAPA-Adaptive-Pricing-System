"""
ACAPA Integration Service
Reuses existing ACAPA machine learning models and algorithm modules
without modifying any core ACAPA source code.
"""

import os
import sys
from datetime import datetime
import joblib
import numpy as np
import pandas as pd
from xgboost import XGBRegressor, XGBClassifier

# Add src/ directory to sys.path so we can import directly from existing ACAPA modules
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(CURRENT_DIR)
BASE_DIR = os.path.dirname(BACKEND_DIR)
SRC_DIR = os.path.join(BASE_DIR, "src")
MODEL_DIR = os.path.join(BASE_DIR, "models")

if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from vector_engine import build_state_vector, build_prediction_vector
from conflict_detector import calculate_angle, classify_conflict
from temporal_decay import calculate_decay_weight
from stability_engine import calculate_stability

from database import get_db_cursor
from services.pricing_policy import calculate_pricing_recommendation

# ============================================================
# LOAD MODELS & METADATA AT STARTUP
# ============================================================

demand_features = joblib.load(os.path.join(MODEL_DIR, "acapa_demand_features.pkl"))
stockout_features = joblib.load(os.path.join(MODEL_DIR, "acapa_stockout_features.pkl"))
stockout_threshold = float(joblib.load(os.path.join(MODEL_DIR, "acapa_stockout_threshold.pkl")))
delivery_features = joblib.load(os.path.join(MODEL_DIR, "acapa_delivery_features.pkl"))

demand_model = XGBRegressor()
demand_model.load_model(os.path.join(MODEL_DIR, "acapa_demand_xgboost.json"))

stockout_model = XGBClassifier()
stockout_model.load_model(os.path.join(MODEL_DIR, "acapa_stockout_xgboost.json"))

delivery_model = XGBRegressor()
delivery_model.load_model(os.path.join(MODEL_DIR, "acapa_delivery_xgboost.json"))


def generate_explanation(
    product_name: str,
    conflict_angle: float,
    conflict_level: str,
    freshness: float,
    stability_score: float,
    stability_band: str,
    stockout_probability: float
) -> str:
    """
    Generate deterministic, human-readable explainability text
    explaining WHY ACAPA made this classification.
    """
    angle_str = f"{conflict_angle:.1f}°"
    score_str = f"{stability_score:.3f}"
    fresh_str = f"{freshness:.2f}"
    stockout_pct = f"{stockout_probability * 100:.1f}%"

    if stability_band == "UNSTABLE":
        if conflict_angle >= 45.0:
            return (
                f"Current state and AI prediction show strong angular divergence ({angle_str}). "
                f"Even with high freshness ({fresh_str}), ACAPA's hard divergence gate enforces an UNSTABLE classification. "
                f"Automatic price adjustments must be withheld to prevent volatile feedback loops."
            )
        else:
            return (
                f"State-prediction divergence is {angle_str} with partial conflict, but overall stability ({score_str}) "
                f"fell below the operational threshold. Classified as UNSTABLE. System withholds automated pricing."
            )

    elif stability_band == "CAUTION":
        return (
            f"State and prediction show moderate divergence ({angle_str}, {conflict_level}) with a stability score of {score_str}. "
            f"While not critically divergent, ACAPA classified this decision as CAUTION. "
            f"Human supervisory review is recommended prior to executing pricing actions."
        )

    else:  # SAFE
        return (
            f"AI prediction is fresh ({fresh_str}) and closely aligned with the current state ({angle_str} divergence, ALIGNED). "
            f"With a composite stability score of {score_str}, ACAPA classified this decision as SAFE. "
            f"Pricing action may be executed safely within defined operational bounds."
        )


def _evaluate_row(row: dict) -> dict:
    """
    Executes the ACAPA pipeline for a single product record from PostgreSQL.
    """
    # 1. Prepare ML Inputs
    demand_input = pd.DataFrame([
        {feat: float(row[feat]) for feat in demand_features}
    ]).astype(float)

    stockout_input = pd.DataFrame([
        {feat: float(row[feat]) for feat in stockout_features}
    ]).astype(float)

    delivery_input = pd.DataFrame([
        {feat: float(row[feat]) for feat in delivery_features}
    ]).astype(float)

    # 2. Run XGBoost Predictions
    predicted_demand = float(demand_model.predict(demand_input)[0])
    stockout_probability = float(stockout_model.predict_proba(stockout_input)[0][1])
    stockout_risk = bool(stockout_probability >= stockout_threshold)
    predicted_delivery_delay = float(delivery_model.predict(delivery_input)[0])

    predicted_at = datetime.now()

    # 3. Build Vectors using existing vector_engine
    state_vector = build_state_vector(
        demand_score=float(row["demand_score"]),
        inventory=float(row["inventory"]),
        delivery_delay_minutes=float(row["delivery_delay_minutes"])
    )

    prediction_vector = build_prediction_vector(
        predicted_future_demand=predicted_demand,
        stockout_probability=stockout_probability,
        predicted_delivery_delay=predicted_delivery_delay
    )

    # 4. Conflict Detection using existing conflict_detector
    conflict_angle = calculate_angle(state_vector, prediction_vector)
    conflict_level = classify_conflict(conflict_angle)

    # 5. Temporal Decay using existing temporal_decay
    decay_weight = calculate_decay_weight(predicted_at=predicted_at)

    # 6. Stability Engine using existing stability_engine
    stability_result = calculate_stability(
        conflict_angle=float(conflict_angle),
        decay_weight=float(decay_weight),
        stockout_probability=float(stockout_probability)
    )

    conflict_reliability = stability_result["conflict_reliability"]
    freshness = stability_result["freshness"]
    prediction_certainty = stability_result["prediction_certainty"]
    stability_score = stability_result["stability_score"]
    stability_band = stability_result["stability_band"]

    # 7. Explainability
    explanation = generate_explanation(
        product_name=row["product_name"],
        conflict_angle=conflict_angle,
        conflict_level=conflict_level,
        freshness=freshness,
        stability_score=stability_score,
        stability_band=stability_band,
        stockout_probability=stockout_probability
    )

    # 8. Pricing Recommendation Policy Layer
    pricing = calculate_pricing_recommendation(
        current_price=float(row["price"]),
        demand_score=float(row["demand_score"]),
        inventory=int(row["inventory"]),
        predicted_demand=predicted_demand,
        stockout_probability=stockout_probability,
        stability_band=stability_band,
        stability_score=stability_score
    )

    return {
        "product_id": int(row["product_id"]),
        "product_name": row["product_name"],
        "current_price": float(row["price"]),
        "inventory": int(row["inventory"]),
        "demand_score": float(row["demand_score"]),
        "delivery_delay_minutes": float(row["delivery_delay_minutes"]),
        "sales_quantity": int(row["sales_quantity"]),
        
        # Predictions
        "predicted_future_demand": round(predicted_demand, 2),
        "stockout_probability": round(stockout_probability, 6),
        "stockout_risk": stockout_risk,
        "predicted_delivery_delay": round(predicted_delivery_delay, 2),
        "predicted_at": predicted_at.isoformat(),

        # Vectors & Conflict
        "state_vector": [round(x, 4) for x in state_vector.tolist()],
        "prediction_vector": [round(x, 4) for x in prediction_vector.tolist()],
        "conflict_angle": round(conflict_angle, 2),
        "conflict_level": conflict_level,

        # Stability Metrics
        "decay_weight": round(decay_weight, 4),
        "conflict_reliability": round(conflict_reliability, 4),
        "freshness": round(freshness, 4),
        "prediction_certainty": round(prediction_certainty, 4),
        "stability_score": round(stability_score, 4),
        "stability_band": stability_band,

        # Explainability & Pricing
        "explanation": explanation,
        "pricing_recommendation": pricing
    }


def get_all_acapa_evaluations() -> list:
    """
    Fetch all current products from PostgreSQL and execute ACAPA evaluation.
    """
    query = """
    SELECT
        p.product_id,
        p.product_name,
        p.current_price::float AS price,
        COALESCE(i.stock_quantity, 0) AS inventory,
        COALESCE(d.demand_score, 0)::float AS demand_score,
        COALESCE(
            SUM(
                CASE
                    WHEN o.order_status = 'CONFIRMED'
                    AND o.created_at >= CURRENT_TIMESTAMP - INTERVAL '1 hour'
                    THEN o.quantity
                    ELSE 0
                END
            ),
            0
        )::float AS sales_quantity,
        COALESCE(dm.average_delay_minutes, 0)::float AS delivery_delay_minutes,
        EXTRACT(HOUR FROM CURRENT_TIMESTAMP)::INT AS hour,
        EXTRACT(DOW FROM CURRENT_TIMESTAMP)::INT AS day_of_week
    FROM products p
    LEFT JOIN inventory i ON p.product_id = i.product_id
    LEFT JOIN demand_metrics d ON p.product_id = d.product_id
    LEFT JOIN delivery_metrics dm ON p.product_id = dm.product_id
    LEFT JOIN orders o ON p.product_id = o.product_id
    GROUP BY
        p.product_id,
        p.product_name,
        p.current_price,
        i.stock_quantity,
        d.demand_score,
        dm.average_delay_minutes
    ORDER BY p.product_id;
    """
    with get_db_cursor() as cursor:
        cursor.execute(query)
        rows = cursor.fetchall()
        return [_evaluate_row(dict(r)) for r in rows]


def get_acapa_evaluation_by_id(product_id: int):
    """
    Fetch a single product and execute ACAPA evaluation.
    """
    query = """
    SELECT
        p.product_id,
        p.product_name,
        p.current_price::float AS price,
        COALESCE(i.stock_quantity, 0) AS inventory,
        COALESCE(d.demand_score, 0)::float AS demand_score,
        COALESCE(
            SUM(
                CASE
                    WHEN o.order_status = 'CONFIRMED'
                    AND o.created_at >= CURRENT_TIMESTAMP - INTERVAL '1 hour'
                    THEN o.quantity
                    ELSE 0
                END
            ),
            0
        )::float AS sales_quantity,
        COALESCE(dm.average_delay_minutes, 0)::float AS delivery_delay_minutes,
        EXTRACT(HOUR FROM CURRENT_TIMESTAMP)::INT AS hour,
        EXTRACT(DOW FROM CURRENT_TIMESTAMP)::INT AS day_of_week
    FROM products p
    LEFT JOIN inventory i ON p.product_id = i.product_id
    LEFT JOIN demand_metrics d ON p.product_id = d.product_id
    LEFT JOIN delivery_metrics dm ON p.product_id = dm.product_id
    LEFT JOIN orders o ON p.product_id = o.product_id
    WHERE p.product_id = %s
    GROUP BY
        p.product_id,
        p.product_name,
        p.current_price,
        i.stock_quantity,
        d.demand_score,
        dm.average_delay_minutes;
    """
    with get_db_cursor() as cursor:
        cursor.execute(query, (product_id,))
        row = cursor.fetchone()
        if not row:
            return None
        return _evaluate_row(dict(row))
