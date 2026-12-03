import numpy as np


# -------------------------------------------------
# HELPER FUNCTION
# -------------------------------------------------

def clamp(value, minimum=0.0, maximum=1.0):
    return max(minimum, min(value, maximum))


# -------------------------------------------------
# STATE VECTOR
# -------------------------------------------------

def build_state_vector(
    demand_score,
    inventory,
    delivery_delay_minutes
):

    # Demand normalization
    demand_signal = clamp(
        demand_score / 100.0
    )

    # Inventory risk:
    # lower inventory = higher risk
    inventory_risk_signal = clamp(
        1.0 - (inventory / 200.0)
    )

    # Delivery delay normalization
    delivery_signal = clamp(
        delivery_delay_minutes / 60.0
    )

    vector = np.array([
        demand_signal,
        inventory_risk_signal,
        delivery_signal
    ], dtype=float)

    return vector


# -------------------------------------------------
# PREDICTION VECTOR
# -------------------------------------------------

def build_prediction_vector(
    predicted_future_demand,
    stockout_probability,
    predicted_delivery_delay
):

    demand_signal = clamp(
        predicted_future_demand / 100.0
    )

    inventory_risk_signal = clamp(
        stockout_probability
    )

    delivery_signal = clamp(
        predicted_delivery_delay / 60.0
    )

    vector = np.array([
        demand_signal,
        inventory_risk_signal,
        delivery_signal
    ], dtype=float)

    return vector

if __name__ == "__main__":

    state_vector = build_state_vector(
        demand_score=50,
        inventory=100,
        delivery_delay_minutes=20
    )

    prediction_vector = build_prediction_vector(
        predicted_future_demand=49.31,
        stockout_probability=0.0,
        predicted_delivery_delay=31.60
    )

    print("State Vector:")
    print(state_vector)

    print("\nPrediction Vector:")
    print(prediction_vector)