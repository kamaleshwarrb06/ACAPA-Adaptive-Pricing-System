import numpy as np


def calculate_angle(vector1, vector2):

    v1 = np.array(vector1, dtype=float)
    v2 = np.array(vector2, dtype=float)

    magnitude1 = np.linalg.norm(v1)
    magnitude2 = np.linalg.norm(v2)

    if magnitude1 == 0 or magnitude2 == 0:
        return 0.0

    cosine_similarity = (
        np.dot(v1, v2)
        /
        (magnitude1 * magnitude2)
    )

    # Prevent floating-point errors
    cosine_similarity = np.clip(
        cosine_similarity,
        -1.0,
        1.0
    )

    angle_radians = np.arccos(
        cosine_similarity
    )

    angle_degrees = np.degrees(
        angle_radians
    )

    return float(angle_degrees)


def classify_conflict(angle):

    if angle < 20:
        return "ALIGNED"

    elif angle < 45:
        return "PARTIAL_CONFLICT"

    else:
        return "STRONG_CONFLICT"


if __name__ == "__main__":

    state_vector = [
        0.50,
        0.50,
        0.33
    ]

    prediction_vector = [
        0.49,
        0.00,
        0.53
    ]

    angle = calculate_angle(
        state_vector,
        prediction_vector
    )

    conflict = classify_conflict(
        angle
    )

    print(
        "Conflict Angle:",
        round(angle, 2),
        "degrees"
    )

    print(
        "Conflict Level:",
        conflict
    )