"""
ACAPA Module 18B — Transactional Stabilization API Routes
Exposes endpoints for stream snapshots, constraint evaluation,
dual-angle control envelopes, and read-only candidate simulation.
"""

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from services.stabilization_service import (
    get_stabilization_summary,
    evaluate_product_stabilization,
    get_product_events,
    simulate_control_candidate,
)

router = APIRouter(
    prefix="/api/stabilization",
    tags=["Transactional Stabilization"]
)


class SimulationRequest(BaseModel):
    product_id: int = Field(..., description="Target product ID (must exist in products catalog)", ge=1)
    proposed_price: float = Field(..., description="Hypothetical candidate price to test against envelope", gt=0.0)


@router.get("/summary")
def get_summary():
    """
    Returns compact transactional stabilization status for all active products.
    Includes active window event counts, constraint violations, and envelope decisions.
    """
    try:
        summaries = get_stabilization_summary()
        return summaries
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate transactional stabilization summary: {str(e)}"
        )


@router.get("/{product_id}")
def get_product_stabilization(
    product_id: int,
    window_seconds: int = Query(60, ge=10, le=3600, description="Rolling window duration in seconds")
):
    """
    Returns complete transactional stabilization analysis for a single product.
    Includes current state, reconstructed G_obs vector, G_des vector,
    all 3 prototype candidate controls (-5%, HOLD, +5%), dual angles, and selected recommendation.
    """
    try:
        analysis = evaluate_product_stabilization(product_id, window_seconds=window_seconds)
        return analysis
    except ValueError as ve:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(ve)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to evaluate stabilization for product {product_id}: {str(e)}"
        )


@router.get("/{product_id}/events")
def get_events(
    product_id: int,
    limit: int = Query(30, ge=1, le=100, description="Maximum number of historical transactions to return")
):
    """
    Returns recent transaction events and calculated gradients for a product from change_log.
    """
    try:
        events = get_product_events(product_id, limit=limit)
        return events
    except ValueError as ve:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(ve)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve transaction events for product {product_id}: {str(e)}"
        )


@router.post("/simulate")
def simulate_candidate(request: SimulationRequest):
    """
    Read-only simulation endpoint.
    Tests an arbitrary proposed price against live constraints, G_obs stream, and the Module 14B stability envelope.
    NEVER updates PostgreSQL products.current_price.
    """
    try:
        simulation_result = simulate_control_candidate(
            product_id=request.product_id,
            proposed_price=request.proposed_price
        )
        return simulation_result
    except ValueError as ve:
        # Check if product not found or price validation
        msg = str(ve)
        if "not found" in msg.lower():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=msg
            )
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=msg
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Simulation failed: {str(e)}"
        )
