import math
from datetime import datetime


def calculate_decay_weight(
    predicted_at,
    current_time=None,
    decay_lambda=0.02
):

    if current_time is None:
        current_time = datetime.now()

    # Convert pandas Timestamp if needed
    if hasattr(predicted_at, "to_pydatetime"):
        predicted_at = predicted_at.to_pydatetime()

    age_seconds = (
        current_time - predicted_at
    ).total_seconds()

    age_minutes = max(
        0.0,
        age_seconds / 60.0
    )

    decay_weight = math.exp(
        -decay_lambda * age_minutes
    )

    return float(decay_weight)


if __name__ == "__main__":

    from datetime import timedelta

    now = datetime.now()

    example_prediction_time = (
        now - timedelta(minutes=30)
    )

    weight = calculate_decay_weight(
        predicted_at=example_prediction_time,
        current_time=now
    )

    print(
        "Prediction age: 30 minutes"
    )

    print(
        "Decay weight:",
        round(weight, 4)
    )