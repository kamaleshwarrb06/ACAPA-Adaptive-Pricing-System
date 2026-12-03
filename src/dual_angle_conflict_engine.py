import math


# =========================================================
# ACAPA DUAL-ANGLE TRANSACTIONAL CONFLICT ENGINE
# Module 14B.8
# =========================================================
#
# Vector order:
#
# [Price, Demand, Inventory, Delivery Delay]
#
#
# ANGLE 1:
#
# theta_state = angle(Gobs, Gdes)
#
# Measures whether observed transactional movement is
# consistent with the desired stabilization direction.
#
#
# ANGLE 2:
#
# theta_control = angle(Gdes, Gctrl)
#
# Measures whether a proposed control action supports
# the desired stabilization direction.
#
#
# IMPORTANT:
#
# These two angles have different meanings and must not
# be combined or described as the same conflict.
# =========================================================


EPSILON = 1e-12


# =========================================================
# VECTOR HELPERS
# =========================================================

def vector_magnitude(vector):

    return math.sqrt(
        sum(
            float(value) ** 2
            for value in vector
        )
    )


def dot_product(
    vector_a,
    vector_b
):

    return sum(
        float(a) * float(b)
        for a, b in zip(
            vector_a,
            vector_b
        )
    )


def normalize_vector(vector):

    magnitude = (
        vector_magnitude(
            vector
        )
    )

    if magnitude <= EPSILON:

        return [
            0.0
            for _ in vector
        ]

    return [
        float(value) / magnitude
        for value in vector
    ]


# =========================================================
# GENERIC ANGLE
# =========================================================

def calculate_vector_angle(
    vector_a,
    vector_b
):

    magnitude_a = (
        vector_magnitude(
            vector_a
        )
    )

    magnitude_b = (
        vector_magnitude(
            vector_b
        )
    )

    if magnitude_a <= EPSILON:

        return {
            "status":
                "FIRST_VECTOR_ZERO",

            "angle_degrees":
                None,

            "cosine_similarity":
                None,
        }

    if magnitude_b <= EPSILON:

        return {
            "status":
                "SECOND_VECTOR_ZERO",

            "angle_degrees":
                None,

            "cosine_similarity":
                None,
        }

    cosine = (
        dot_product(
            vector_a,
            vector_b
        )
        /
        (
            magnitude_a
            * magnitude_b
        )
    )

    # Numerical safety.
    cosine = max(
        -1.0,
        min(
            1.0,
            cosine
        )
    )

    angle = math.degrees(
        math.acos(
            cosine
        )
    )

    return {
        "status":
            "ANGLE_AVAILABLE",

        "angle_degrees":
            angle,

        "cosine_similarity":
            cosine,
    }


# =========================================================
# STATE-CONFLICT CLASSIFICATION
# =========================================================

def classify_state_conflict(
    angle
):

    if angle is None:

        return None

    # Prototype geometric bands.
    #
    # These are experimental classification thresholds,
    # not claimed as universal optimal values.

    if angle < 45.0:

        return (
            "STABILIZING_MOVEMENT"
        )

    if angle < 90.0:

        return (
            "PARTIAL_STATE_DIVERGENCE"
        )

    if angle < 135.0:

        return (
            "STATE_CONFLICT"
        )

    return (
        "STRONG_STATE_CONFLICT"
    )


# =========================================================
# CONTROL-CONFLICT CLASSIFICATION
# =========================================================

def classify_control_conflict(
    angle
):

    if angle is None:

        return None

    if angle < 45.0:

        return "ALIGNED"

    if angle < 90.0:

        return "PARTIAL_DIVERGENCE"

    if angle < 135.0:

        return "ORTHOGONAL_CONFLICT"

    return "OPPOSING_CONTROL"


# =========================================================
# ALIGNMENT SCORE
# =========================================================

def calculate_alignment(
    angle
):

    if angle is None:

        return None

    return max(
        0.0,
        min(
            1.0,
            1.0
            - (
                float(angle)
                / 180.0
            )
        )
    )


# =========================================================
# STATE ANGLE
# =========================================================

def evaluate_state_conflict(
    observed_vector,
    desired_vector
):

    result = (
        calculate_vector_angle(
            observed_vector,
            desired_vector
        )
    )

    # -----------------------------------------------------
    # Meaningful edge cases
    # -----------------------------------------------------

    if (
        result["status"]
        == "FIRST_VECTOR_ZERO"
    ):

        return {
            "status":
                "NO_OBSERVED_MOVEMENT",

            "angle_degrees":
                None,

            "cosine_similarity":
                None,

            "alignment":
                None,

            "conflict_class":
                "NO_OBSERVED_MOVEMENT",
        }

    if (
        result["status"]
        == "SECOND_VECTOR_ZERO"
    ):

        return {
            "status":
                "NO_STABILIZATION_REQUIRED",

            "angle_degrees":
                None,

            "cosine_similarity":
                None,

            "alignment":
                None,

            "conflict_class":
                "NO_STABILIZATION_REQUIRED",
        }

    angle = (
        result[
            "angle_degrees"
        ]
    )

    return {
        "status":
            "ANGLE_AVAILABLE",

        "angle_degrees":
            angle,

        "cosine_similarity":
            result[
                "cosine_similarity"
            ],

        "alignment":
            calculate_alignment(
                angle
            ),

        "conflict_class":
            classify_state_conflict(
                angle
            ),
    }


# =========================================================
# CONTROL ANGLE
# =========================================================

def evaluate_control_conflict(
    desired_vector,
    control_vector
):

    result = (
        calculate_vector_angle(
            desired_vector,
            control_vector
        )
    )

    if (
        result["status"]
        == "FIRST_VECTOR_ZERO"
    ):

        return {
            "status":
                "NO_STABILIZATION_REQUIRED",

            "angle_degrees":
                None,

            "cosine_similarity":
                None,

            "alignment":
                None,

            "conflict_class":
                "NO_STABILIZATION_REQUIRED",
        }

    if (
        result["status"]
        == "SECOND_VECTOR_ZERO"
    ):

        return {
            "status":
                "NO_CONTROL_DIRECTION",

            "angle_degrees":
                None,

            "cosine_similarity":
                None,

            "alignment":
                None,

            "conflict_class":
                "NO_CONTROL_DIRECTION",
        }

    angle = (
        result[
            "angle_degrees"
        ]
    )

    return {
        "status":
            "ANGLE_AVAILABLE",

        "angle_degrees":
            angle,

        "cosine_similarity":
            result[
                "cosine_similarity"
            ],

        "alignment":
            calculate_alignment(
                angle
            ),

        "conflict_class":
            classify_control_conflict(
                angle
            ),
    }


# =========================================================
# COMPLETE DUAL-ANGLE EVALUATION
# =========================================================

def evaluate_dual_angle_conflict(
    observed_vector,
    desired_vector,
    control_vector
):

    state_result = (
        evaluate_state_conflict(
            observed_vector=
                observed_vector,

            desired_vector=
                desired_vector
        )
    )

    control_result = (
        evaluate_control_conflict(
            desired_vector=
                desired_vector,

            control_vector=
                control_vector
        )
    )

    return {
        "observed_vector":
            observed_vector,

        "desired_vector":
            desired_vector,

        "control_vector":
            control_vector,

        "state_conflict":
            state_result,

        "control_conflict":
            control_result,
    }


# =========================================================
# DISPLAY
# =========================================================

def format_vector(vector):

    return [
        round(
            float(value),
            6
        )
        for value in vector
    ]


def print_dual_angle_result(
    title,
    result
):

    print(
        "\n"
        + "=" * 78
    )

    print(title)

    print(
        "=" * 78
    )

    print(
        "\nVECTOR ORDER"
    )

    print(
        "[Price, Demand, Inventory, Delivery Delay]"
    )

    print(
        "\nObserved Gobs :",
        format_vector(
            result[
                "observed_vector"
            ]
        )
    )

    print(
        "Desired Gdes  :",
        format_vector(
            result[
                "desired_vector"
            ]
        )
    )

    print(
        "Control Gctrl :",
        format_vector(
            result[
                "control_vector"
            ]
        )
    )


    # -----------------------------------------------------
    # STATE ANGLE
    # -----------------------------------------------------

    state = (
        result[
            "state_conflict"
        ]
    )

    print(
        "\nSTATE / TRANSACTIONAL CONFLICT"
    )

    print(
        f"Status         : "
        f"{state['status']}"
    )

    if (
        state[
            "angle_degrees"
        ]
        is not None
    ):

        print(
            f"Theta_state    : "
            f"{state['angle_degrees']:.4f} degrees"
        )

        print(
            f"Cosine         : "
            f"{state['cosine_similarity']:.6f}"
        )

        print(
            f"Alignment      : "
            f"{state['alignment']:.6f}"
        )

    else:

        print(
            "Theta_state    : undefined"
        )

        print(
            "Cosine         : not applicable"
        )

        print(
            "Alignment      : not applicable"
        )

    print(
        f"State Class    : "
        f"{state['conflict_class']}"
    )


    # -----------------------------------------------------
    # CONTROL ANGLE
    # -----------------------------------------------------

    control = (
        result[
            "control_conflict"
        ]
    )

    print(
        "\nCONTROL / STABILIZATION CONFLICT"
    )

    print(
        f"Status         : "
        f"{control['status']}"
    )

    if (
        control[
            "angle_degrees"
        ]
        is not None
    ):

        print(
            f"Theta_control  : "
            f"{control['angle_degrees']:.4f} degrees"
        )

        print(
            f"Cosine         : "
            f"{control['cosine_similarity']:.6f}"
        )

        print(
            f"Alignment      : "
            f"{control['alignment']:.6f}"
        )

    else:

        print(
            "Theta_control  : undefined"
        )

        print(
            "Cosine         : not applicable"
        )

        print(
            "Alignment      : not applicable"
        )

    print(
        f"Control Class  : "
        f"{control['conflict_class']}"
    )

    print(
        "=" * 78
    )


# =========================================================
# CONTROLLED TESTS
# =========================================================

if __name__ == "__main__":

    # -----------------------------------------------------
    # TEST 1
    #
    # Based approximately on the latest live ACAPA stream.
    #
    # Observed:
    #   demand rising
    #   inventory falling
    #   delay rising
    #
    # Desired:
    #   demand falling
    #   inventory rising
    #   delay falling
    #
    # Therefore theta_state should be close to 180 degrees.
    #
    # Proposed +5% control:
    #   demand down
    #   inventory up
    #   delay down
    #
    # Therefore theta_control should be small.
    # -----------------------------------------------------

    gobs_1 = [
        0.0,
        0.01,
        -0.005,
        0.016667,
    ]

    gdes_1 = [
        0.0,
        -0.21,
        0.105,
        -0.266667,
    ]

    gctrl_1 = [
        0.0,
        -0.05,
        0.03,
        -0.02,
    ]

    result_1 = (
        evaluate_dual_angle_conflict(
            observed_vector=
                gobs_1,

            desired_vector=
                gdes_1,

            control_vector=
                gctrl_1
        )
    )

    print_dual_angle_result(
        "TEST 1 — DETERIORATING STATE + ALIGNED CONTROL",
        result_1
    )


    # -----------------------------------------------------
    # TEST 2
    #
    # State already moving toward stabilization,
    # and control also supports stabilization.
    # -----------------------------------------------------

    gobs_2 = [
        0.0,
        -0.15,
        0.08,
        -0.20,
    ]

    gdes_2 = [
        0.0,
        -0.20,
        0.10,
        -0.25,
    ]

    gctrl_2 = [
        0.0,
        -0.05,
        0.03,
        -0.02,
    ]

    result_2 = (
        evaluate_dual_angle_conflict(
            observed_vector=
                gobs_2,

            desired_vector=
                gdes_2,

            control_vector=
                gctrl_2
        )
    )

    print_dual_angle_result(
        "TEST 2 — STABILIZING STATE + ALIGNED CONTROL",
        result_2
    )


    # -----------------------------------------------------
    # TEST 3
    #
    # State deteriorating and proposed control also
    # opposes stabilization.
    # -----------------------------------------------------

    gobs_3 = [
        0.0,
        0.15,
        -0.08,
        0.20,
    ]

    gdes_3 = [
        0.0,
        -0.20,
        0.10,
        -0.25,
    ]

    gctrl_3 = [
        0.0,
        0.05,
        -0.03,
        0.02,
    ]

    result_3 = (
        evaluate_dual_angle_conflict(
            observed_vector=
                gobs_3,

            desired_vector=
                gdes_3,

            control_vector=
                gctrl_3
        )
    )

    print_dual_angle_result(
        "TEST 3 — DETERIORATING STATE + OPPOSING CONTROL",
        result_3
    )


    # -----------------------------------------------------
    # TEST 4
    #
    # No observed transactional movement.
    # -----------------------------------------------------

    result_4 = (
        evaluate_dual_angle_conflict(
            observed_vector=[
                0.0,
                0.0,
                0.0,
                0.0,
            ],

            desired_vector=[
                0.0,
                -0.20,
                0.10,
                -0.25,
            ],

            control_vector=[
                0.0,
                -0.05,
                0.03,
                -0.02,
            ]
        )
    )

    print_dual_angle_result(
        "TEST 4 — NO OBSERVED TRANSACTION MOVEMENT",
        result_4
    )


    # -----------------------------------------------------
    # TEST 5
    #
    # No stabilization is required.
    # -----------------------------------------------------

    result_5 = (
        evaluate_dual_angle_conflict(
            observed_vector=[
                0.0,
                0.05,
                -0.02,
                0.03,
            ],

            desired_vector=[
                0.0,
                0.0,
                0.0,
                0.0,
            ],

            control_vector=[
                0.0,
                -0.05,
                0.03,
                -0.02,
            ]
        )
    )

    print_dual_angle_result(
        "TEST 5 — NO STABILIZATION REQUIRED",
        result_5
    )