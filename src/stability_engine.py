# ============================================================
# ACAPA STABILITY ENGINE
# ============================================================
#
# Mathematical interpretation
# ---------------------------
#
# The current ACAPA vectors contain only non-negative
# normalized values.
#
# Therefore the angular divergence between:
#
#   current state vector
#
# and
#
#   predicted future-state vector
#
# is theoretically bounded by:
#
#       0 degrees <= theta <= 90 degrees
#
# Accordingly, conflict/divergence reliability must be
# normalized using 90 degrees rather than 180 degrees.
#
#
# Stability equation:
#
#   Stability =
#
#       0.50 * divergence_reliability
#     + 0.30 * freshness
#     + 0.20 * prediction_decisiveness
#
#
# where:
#
# divergence_reliability =
#
#       1 - (divergence_angle / 90)
#
#
# freshness =
#
#       temporal decay weight
#
#
# prediction_decisiveness =
#
#       |2p - 1|
#
# where p is the stockout probability.
#
# IMPORTANT:
#
# prediction_decisiveness is NOT yet calibrated
# probabilistic uncertainty across all three models.
#
# ============================================================


# ============================================================
# 1. CLAMP UTILITY
# ============================================================

def clamp(
    value,
    minimum=0.0,
    maximum=1.0
):

    return max(
        minimum,
        min(
            value,
            maximum
        )
    )


# ============================================================
# 2. DIVERGENCE RELIABILITY
# ============================================================

def calculate_divergence_reliability(
    conflict_angle
):

    """
    Convert state-prediction angular divergence into
    a normalized reliability score.

    Current ACAPA vectors are non-negative.

    Therefore:

        0 degrees  -> reliability 1.0
        45 degrees -> reliability 0.5
        90 degrees -> reliability 0.0

    Angles outside the theoretical range are clamped
    defensively.
    """

    angle = max(
        0.0,
        min(
            float(conflict_angle),
            90.0
        )
    )


    reliability = (

        1.0

        -

        (
            angle
            /
            90.0
        )
    )


    return clamp(
        reliability
    )


# ============================================================
# 3. PREDICTION DECISIVENESS
# ============================================================

def calculate_prediction_decisiveness(
    stockout_probability
):

    """
    Measures how far the binary classifier probability
    lies from maximum uncertainty at p = 0.5.

    p = 0.0 -> decisiveness = 1.0

    p = 0.5 -> decisiveness = 0.0

    p = 1.0 -> decisiveness = 1.0

    This is a classifier decisiveness measure,
    NOT full calibrated uncertainty.
    """

    probability = clamp(
        float(
            stockout_probability
        )
    )


    decisiveness = abs(

        2.0
        *
        probability

        -

        1.0
    )


    return clamp(
        decisiveness
    )


# ============================================================
# 4. STABILITY CALCULATION
# ============================================================

def calculate_stability(
    conflict_angle,
    decay_weight,
    stockout_probability
):

    # --------------------------------------------------------
    # State-prediction divergence reliability
    # --------------------------------------------------------

    conflict_reliability = (
        calculate_divergence_reliability(
            conflict_angle
        )
    )


    # --------------------------------------------------------
    # Temporal freshness
    # --------------------------------------------------------

    freshness = clamp(
        float(
            decay_weight
        )
    )


    # --------------------------------------------------------
    # Stockout classifier decisiveness
    # --------------------------------------------------------

    prediction_certainty = (
        calculate_prediction_decisiveness(
            stockout_probability
        )
    )


    # --------------------------------------------------------
    # Weighted stability score
    # --------------------------------------------------------

    stability_score = (

        0.50
        *
        conflict_reliability

        +

        0.30
        *
        freshness

        +

        0.20
        *
        prediction_certainty
    )


    stability_score = clamp(
        stability_score
    )


    # ========================================================
    # 5. CONFLICT-AWARE STABILITY GATE
    # ========================================================
    #
    # Angular thresholds remain prototype thresholds.
    #
    # < 20 degrees
    #       aligned
    #
    # 20-45 degrees
    #       partial divergence/conflict
    #
    # >= 45 degrees
    #       strong divergence/conflict
    #
    #
    # Strong divergence is never considered SAFE even if
    # freshness or classifier decisiveness is high.
    # ========================================================

    if conflict_angle >= 45.0:

        stability_band = (
            "UNSTABLE"
        )


    elif conflict_angle >= 20.0:

        if stability_score >= 0.60:

            stability_band = (
                "CAUTION"
            )

        else:

            stability_band = (
                "UNSTABLE"
            )


    else:

        if stability_score >= 0.80:

            stability_band = (
                "SAFE"
            )

        elif stability_score >= 0.60:

            stability_band = (
                "CAUTION"
            )

        else:

            stability_band = (
                "UNSTABLE"
            )


    # ========================================================
    # 6. RETURN RESULT
    # ========================================================

    return {

        # Kept under the existing key name so current
        # prediction_service.py and ledger code do not break.

        "conflict_reliability":
            float(
                conflict_reliability
            ),

        "freshness":
            float(
                freshness
            ),

        # Existing API key retained for compatibility.
        #
        # Semantically this should currently be interpreted
        # as classifier decisiveness.

        "prediction_certainty":
            float(
                prediction_certainty
            ),

        "stability_score":
            float(
                stability_score
            ),

        "stability_band":
            stability_band
    }