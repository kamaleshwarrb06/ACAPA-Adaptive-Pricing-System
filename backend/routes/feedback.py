"""
Feedback History API routes.
Reads historical evaluation data from acapa_feedback_ledger in PostgreSQL.
"""

from typing import Optional
from fastapi import APIRouter, Query
from database import get_db_cursor

router = APIRouter(prefix="/api/feedback", tags=["Feedback History"])


@router.get("")
def get_feedback_history(
    product_id: Optional[int] = Query(None, description="Filter by product ID"),
    stability_band: Optional[str] = Query(None, description="Filter by stability band (SAFE, CAUTION, UNSTABLE)"),
    feedback_status: Optional[str] = Query(None, description="Filter by status (PENDING, EVALUATED)"),
    limit: int = Query(50, ge=1, le=500, description="Max records to return")
):
    """
    Retrieve historical predictions and evaluated feedback from acapa_feedback_ledger.
    """
    conditions = ["1=1"]
    params = []

    if product_id is not None:
        conditions.append("l.product_id = %s")
        params.append(product_id)

    if stability_band:
        conditions.append("l.stability_band = %s")
        params.append(stability_band.upper())

    if feedback_status:
        conditions.append("l.feedback_status = %s")
        params.append(feedback_status.upper())

    where_clause = " AND ".join(conditions)

    query = f"""
    SELECT
        l.ledger_id,
        l.product_id,
        p.product_name,
        l.predicted_at,
        l.target_at,
        l.predicted_future_demand::float AS predicted_demand,
        l.actual_future_demand::float AS actual_demand,
        l.demand_error::float AS demand_error,
        l.stockout_probability::float AS stockout_probability,
        l.actual_stockout,
        l.stockout_correct,
        l.predicted_delivery_delay::float AS predicted_delay,
        l.actual_delivery_delay::float AS actual_delay,
        l.delivery_error::float AS delivery_error,
        l.conflict_angle::float AS conflict_angle,
        l.conflict_level,
        l.freshness::float AS freshness,
        l.stability_score::float AS stability_score,
        l.stability_band,
        l.feedback_status,
        l.evaluated_at
    FROM acapa_feedback_ledger l
    LEFT JOIN products p ON l.product_id = p.product_id
    WHERE {where_clause}
    ORDER BY l.ledger_id DESC
    LIMIT %s;
    """
    params.append(limit)

    with get_db_cursor() as cursor:
        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()
        return list(rows)
