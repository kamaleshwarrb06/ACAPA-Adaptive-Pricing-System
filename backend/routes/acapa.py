"""
ACAPA Analysis and Dashboard routes.
Exposes state-prediction divergence, stability scores, and high-level summaries.
"""

from fastapi import APIRouter, HTTPException
from services.acapa_service import get_all_acapa_evaluations, get_acapa_evaluation_by_id

router = APIRouter(tags=["ACAPA Intelligence"])


@router.get("/api/acapa")
def get_all_acapa_analysis():
    """
    Fetch comprehensive ACAPA analysis for all products.
    """
    return get_all_acapa_evaluations()


@router.get("/api/acapa/{product_id}")
def get_acapa_analysis_by_id(product_id: int):
    """
    Fetch detailed ACAPA analysis for a single product.
    """
    eval_result = get_acapa_evaluation_by_id(product_id)
    if not eval_result:
        raise HTTPException(status_code=404, detail=f"Product {product_id} not found")
    return eval_result


@router.get("/api/dashboard/summary")
def get_dashboard_summary():
    """
    Fetch executive dashboard metrics: KPI card totals and product status breakdown.
    """
    evaluations = get_all_acapa_evaluations()
    total_products = len(evaluations)
    safe_count = sum(1 for e in evaluations if e["stability_band"] == "SAFE")
    caution_count = sum(1 for e in evaluations if e["stability_band"] == "CAUTION")
    unstable_count = sum(1 for e in evaluations if e["stability_band"] == "UNSTABLE")

    products_overview = [
        {
            "product_id": e["product_id"],
            "product_name": e["product_name"],
            "current_price": e["current_price"],
            "inventory": e["inventory"],
            "demand": e["demand_score"],
            "predicted_demand": e["predicted_future_demand"],
            "stockout_risk_pct": round(e["stockout_probability"] * 100, 2),
            "conflict_angle": e["conflict_angle"],
            "stability_score": e["stability_score"],
            "stability_band": e["stability_band"],
            "recommended_action": e["pricing_recommendation"]["action"],
            "recommended_price": e["pricing_recommendation"]["recommended_price"],
            "pricing_status": e["pricing_recommendation"]["status_flag"],
            "explanation": e["explanation"]
        }
        for e in evaluations
    ]

    recent_activity = []
    try:
        from database import get_db_cursor
        with get_db_cursor() as cur:
            cur.execute("""
                SELECT
                    cl.change_id,
                    cl.table_name,
                    cl.operation_type,
                    cl.changed_at,
                    cl.changed_fields,
                    cl.change_summary,
                    COALESCE(cl.record_id, (cl.new_data->>'product_id')::int, (cl.old_data->>'product_id')::int) as product_id,
                    p.product_name
                FROM change_log cl
                LEFT JOIN products p ON p.product_id = COALESCE(cl.record_id, (cl.new_data->>'product_id')::int, (cl.old_data->>'product_id')::int)
                ORDER BY cl.changed_at DESC, cl.change_id DESC
                LIMIT 6
            """)
            act_rows = cur.fetchall()
            for r in act_rows:
                tbl = r["table_name"] or "system"
                cf = r["changed_fields"] or {}
                field_name = list(cf.keys())[0] if isinstance(cf, dict) and cf else tbl
                
                title = f"{field_name.replace('_', ' ').capitalize()} updated"
                if "demand" in tbl:
                    category = "demand"
                elif "inventory" in tbl:
                    category = "inventory"
                elif "delivery" in tbl:
                    category = "delivery"
                elif "price" in field_name or "products" in tbl:
                    category = "price"
                else:
                    category = "system"

                recent_activity.append({
                    "change_id": r["change_id"],
                    "title": title,
                    "table_name": tbl,
                    "product_name": r["product_name"] or "System",
                    "timestamp": r["changed_at"].isoformat() if r["changed_at"] else None,
                    "category": category
                })
    except Exception as ex:
        print("Failed to fetch recent activity:", ex)

    return {
        "summary": {
            "total_products": total_products,
            "safe_count": safe_count,
            "caution_count": caution_count,
            "unstable_count": unstable_count
        },
        "products": products_overview,
        "recent_activity": recent_activity
    }
