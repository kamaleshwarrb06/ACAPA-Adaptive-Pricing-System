"""
ACAPA Pricing Recommendation Policy Layer

NOTE FOR RESEARCH & EVALUATION:
This module represents a distinct Decision-Policy Layer that consumes ACAPA's
verified stability signals (SAFE / CAUTION / UNSTABLE) to recommend pricing actions.
It is explicitly separated from the core ACAPA stability engine.
"""


def calculate_pricing_recommendation(
    current_price: float,
    demand_score: float,
    inventory: int,
    predicted_demand: float,
    stockout_probability: float,
    stability_band: str,
    stability_score: float
) -> dict:
    """
    Generate an operational pricing recommendation based on ACAPA stability and market signals.
    """
    # 1. UNSTABLE GATE: Withhold automatic adjustments
    if stability_band == "UNSTABLE":
        return {
            "action": "HOLD",
            "recommended_price": round(current_price, 2),
            "percentage_change": 0.0,
            "status_flag": "RE-EVALUATE / HOLD AUTOMATIC PRICE CHANGE",
            "reason": (
                "State-prediction divergence is strong or prediction stability is low. "
                "Automatic price adjustments are withheld until the product state is re-evaluated."
            ),
            "is_policy_layer": True
        }

    # 2. CAUTION GATE: Require human supervisor review
    if stability_band == "CAUTION":
        return {
            "action": "HOLD",
            "recommended_price": round(current_price, 2),
            "percentage_change": 0.0,
            "status_flag": "HUMAN REVIEW REQUIRED",
            "reason": (
                "Partial state-prediction divergence or borderline stability detected. "
                "Manual review by pricing manager is required before applying changes."
            ),
            "is_policy_layer": True
        }

    # 3. SAFE GATE: AI predictions are confirmed stable and reliable
    # Apply conservative, bounded pricing actions based on supply/demand balance
    if predicted_demand > (demand_score * 1.10) and (stockout_probability > 0.25 or inventory < 60):
        # High demand pressure + inventory constraint -> Mild price increase
        pct_change = 5.0
        new_price = round(current_price * (1.0 + pct_change / 100.0), 2)
        return {
            "action": "INCREASE",
            "recommended_price": new_price,
            "percentage_change": pct_change,
            "status_flag": "SAFE TO EXECUTE",
            "reason": (
                f"ACAPA verified SAFE stability. High future demand with tight inventory "
                f"supports a +{pct_change}% adjustment to moderate velocity and protect margins."
            ),
            "is_policy_layer": True
        }

    elif predicted_demand < (demand_score * 0.85) and inventory > 120:
        # Low demand + excess inventory -> Mild discount to clear stock
        pct_change = -5.0
        new_price = round(current_price * (1.0 + pct_change / 100.0), 2)
        return {
            "action": "DECREASE",
            "recommended_price": new_price,
            "percentage_change": pct_change,
            "status_flag": "SAFE TO EXECUTE",
            "reason": (
                f"ACAPA verified SAFE stability. Soft projected demand and surplus stock "
                f"suggest a {pct_change}% adjustment to stimulate sales volume."
            ),
            "is_policy_layer": True
        }

    else:
        # Balanced market conditions
        return {
            "action": "HOLD",
            "recommended_price": round(current_price, 2),
            "percentage_change": 0.0,
            "status_flag": "SAFE (OPTIMAL)",
            "reason": (
                "ACAPA verified SAFE stability. Current pricing is well-aligned with "
                "projected steady demand and stable inventory levels."
            ),
            "is_policy_layer": True
        }
