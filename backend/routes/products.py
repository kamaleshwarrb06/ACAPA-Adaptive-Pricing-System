"""
Product API endpoints for ACAPA backend.
Retrieves live product data from PostgreSQL.
"""

from fastapi import APIRouter, HTTPException
from database import get_db_cursor

router = APIRouter(prefix="/api/products", tags=["Products"])


@router.get("")
def get_all_products():
    """
    Fetch all products with current price, inventory, demand score,
    delivery delay, and confirmed sales from PostgreSQL.
    """
    query = """
    SELECT
        p.product_id,
        p.product_name,
        p.current_price::float AS current_price,
        COALESCE(i.stock_quantity, 0) AS inventory,
        COALESCE(d.demand_score, 0)::float AS demand_score,
        COALESCE(dm.average_delay_minutes, 0)::float AS delivery_delay_minutes,
        COALESCE(
            SUM(
                CASE
                    WHEN o.order_status = 'CONFIRMED'
                    THEN o.quantity
                    ELSE 0
                END
            ),
            0
        )::int AS sales_quantity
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
        return list(rows)


@router.get("/{product_id}")
def get_product_by_id(product_id: int):
    """
    Fetch details for a specific product by its ID.
    """
    query = """
    SELECT
        p.product_id,
        p.product_name,
        p.current_price::float AS current_price,
        COALESCE(i.stock_quantity, 0) AS inventory,
        COALESCE(d.demand_score, 0)::float AS demand_score,
        COALESCE(dm.average_delay_minutes, 0)::float AS delivery_delay_minutes,
        COALESCE(
            SUM(
                CASE
                    WHEN o.order_status = 'CONFIRMED'
                    THEN o.quantity
                    ELSE 0
                END
            ),
            0
        )::int AS sales_quantity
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
            raise HTTPException(status_code=404, detail=f"Product {product_id} not found")
        return dict(row)
