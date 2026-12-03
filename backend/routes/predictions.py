"""
Prediction API routes for ACAPA backend.
Exposes real XGBoost AI predictions.
"""

from fastapi import APIRouter, HTTPException
from services.acapa_service import get_all_acapa_evaluations, get_acapa_evaluation_by_id

router = APIRouter(prefix="/api/predictions", tags=["Predictions"])


@router.get("")
def get_all_predictions():
    """
    Fetch AI predictions across all products.
    """
    evaluations = get_all_acapa_evaluations()
    return [
        {
            "product_id": e["product_id"],
            "product_name": e["product_name"],
            "current_demand": e["demand_score"],
            "predicted_future_demand": e["predicted_future_demand"],
            "inventory": e["inventory"],
            "stockout_probability": e["stockout_probability"],
            "stockout_risk": e["stockout_risk"],
            "current_delivery_delay": e["delivery_delay_minutes"],
            "predicted_delivery_delay": e["predicted_delivery_delay"],
            "predicted_at": e["predicted_at"]
        }
        for e in evaluations
    ]


@router.get("/{product_id}")
def get_prediction_for_product(product_id: int):
    """
    Fetch AI prediction for a single product.
    """
    e = get_acapa_evaluation_by_id(product_id)
    if not e:
        raise HTTPException(status_code=404, detail=f"Product {product_id} not found")
    return {
        "product_id": e["product_id"],
        "product_name": e["product_name"],
        "current_demand": e["demand_score"],
        "predicted_future_demand": e["predicted_future_demand"],
        "inventory": e["inventory"],
        "stockout_probability": e["stockout_probability"],
        "stockout_risk": e["stockout_risk"],
        "current_delivery_delay": e["delivery_delay_minutes"],
        "predicted_delivery_delay": e["predicted_delivery_delay"],
        "predicted_at": e["predicted_at"]
    }
