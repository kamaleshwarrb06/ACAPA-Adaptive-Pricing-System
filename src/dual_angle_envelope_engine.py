import math

from constraint_target_engine import evaluate_constraints
from control_effect_engine import calculate_control_effect
from dual_angle_conflict_engine import evaluate_dual_angle_conflict
from commit_freshness_engine import (
    calculate_freshness_from_age,
    classify_freshness,
)


# =========================================================
# ACAPA DUAL-ANGLE STABILITY ENVELOPE ENGINE
# Module 14B.8B
# =========================================================
#
# ARCHITECTURE
#
# Gobs ----> theta_state ------> State Divergence Ds
#                                  |
# Gdes ----> Constraint Severity --|
#                                  |--> Envelope Score
# Gctrl ---> theta_control ----> Control Alignment Ac
#                                  |
# Event ----> Freshness Fc --------|
#
#
# FINAL PROTOTYPE ENVELOPE:
#
# Se =
#     0.40 * Ac
#   + 0.25 * Fc
#   + 0.15 * V
#   + 0.20 * Ds
#
#
# Ac = 1 - theta_control / 180
#
# Ds = theta_state / 180
#
# V  = normalized constraint severity
#
# Fc = transaction-event freshness
#
#
# IMPORTANT:
#
# Ds is an URGENCY signal.
#
# A high state divergence does NOT mean that an arbitrary
# control action should be authorized.
#
# Control-conflict hard gates are evaluated BEFORE the
# envelope score can authorize an action.
#
#
# Prototype parameters:
#
#   weights
#   thresholds
#   50% LIMIT authority
#
# remain experimental until sensitivity validation.
# =========================================================


EPSILON = 1e-12


# =========================================================
# PROTOTYPE WEIGHTS
# =========================================================

DEFAULT_WEIGHTS = {
    "control_alignment": 0.40,
    "freshness": 0.25,
    "severity": 0.15,
    "state_divergence": 0.20,
}


# =========================================================
# PROTOTYPE ENVELOPE THRESHOLDS
# =========================================================

ALLOW_SCORE_THRESHOLD = 0.80

LIMIT_SCORE_THRESHOLD = 0.60

LIMIT_CONTROL_FRACTION = 0.50


# =========================================================
# HELPERS
# =========================================================

def clamp(
    value,
    minimum=0.0,
    maximum=1.0
):

    return max(
        minimum,
        min(
            maximum,
            float(value)
        )
    )


def vector_magnitude(vector):

    return math.sqrt(
        sum(
            float(value) ** 2
            for value in vector
        )
    )


# =========================================================
# CONSTRAINT SEVERITY
# =========================================================

def calculate_constraint_severity(
    constraint_result
):

    demand = abs(
        constraint_result[
            "demand_evaluation"
        ]["desired_change"]
    )

    inventory = abs(
        constraint_result[
            "inventory_evaluation"
        ]["desired_change"]
    )

    delivery = abs(
        constraint_result[
            "delivery_evaluation"
        ]["desired_change"]
    )

    severity = math.sqrt(
        (
            demand ** 2
            + inventory ** 2
            + delivery ** 2
        )
        / 3.0
    )

    return clamp(
        severity
    )


# =========================================================
# STATE DIVERGENCE / URGENCY
# =========================================================

def calculate_state_divergence(
    state_conflict
):

    angle = (
        state_conflict[
            "angle_degrees"
        ]
    )

    if angle is None:

        return 0.0

    return clamp(
        float(angle)
        / 180.0
    )


# =========================================================
# CONTROL ALIGNMENT
# =========================================================

def calculate_control_alignment(
    control_conflict
):

    angle = (
        control_conflict[
            "angle_degrees"
        ]
    )

    if angle is None:

        return 0.0

    return clamp(
        1.0
        - (
            float(angle)
            / 180.0
        )
    )


# =========================================================
# ENVELOPE SCORE
# =========================================================

def calculate_dual_angle_score(
    control_alignment,
    freshness,
    severity,
    state_divergence,
    weights=None
):

    if weights is None:
        weights = DEFAULT_WEIGHTS

    control_alignment = clamp(
        control_alignment
    )

    freshness = clamp(
        freshness
    )

    severity = clamp(
        severity
    )

    state_divergence = clamp(
        state_divergence
    )

    score = (
        weights[
            "control_alignment"
        ]
        * control_alignment

        + weights[
            "freshness"
        ]
        * freshness

        + weights[
            "severity"
        ]
        * severity

        + weights[
            "state_divergence"
        ]
        * state_divergence
    )

    return clamp(
        score
    )


# =========================================================
# ENVELOPE HARD GATES
# =========================================================

def determine_dual_angle_envelope(
    state_conflict,
    control_conflict,
    envelope_score
):

    state_status = (
        state_conflict[
            "status"
        ]
    )

    control_status = (
        control_conflict[
            "status"
        ]
    )

    control_class = (
        control_conflict[
            "conflict_class"
        ]
    )


    # -----------------------------------------------------
    # No stabilization required
    # -----------------------------------------------------

    if (
        state_status
        == "NO_STABILIZATION_REQUIRED"
        or
        control_status
        == "NO_STABILIZATION_REQUIRED"
    ):

        return {
            "decision":
                "HOLD",

            "permitted_fraction":
                0.0,

            "reason":
                "NO_STABILIZATION_REQUIRED",
        }


    # -----------------------------------------------------
    # No proposed control direction
    # -----------------------------------------------------

    if (
        control_status
        == "NO_CONTROL_DIRECTION"
    ):

        return {
            "decision":
                "HOLD",

            "permitted_fraction":
                0.0,

            "reason":
                "NO_CONTROL_DIRECTION",
        }


    # -----------------------------------------------------
    # HARD CONTROL CONFLICT GATES
    # -----------------------------------------------------

    if (
        control_class
        == "OPPOSING_CONTROL"
    ):

        return {
            "decision":
                "HOLD",

            "permitted_fraction":
                0.0,

            "reason":
                "OPPOSING_CONTROL_GATE",
        }


    if (
        control_class
        == "ORTHOGONAL_CONFLICT"
    ):

        return {
            "decision":
                "HOLD",

            "permitted_fraction":
                0.0,

            "reason":
                "ORTHOGONAL_CONTROL_GATE",
        }


    # -----------------------------------------------------
    # SCORE-BASED AUTHORITY
    # -----------------------------------------------------

    if (
        envelope_score
        >= ALLOW_SCORE_THRESHOLD
    ):

        return {
            "decision":
                "ALLOW",

            "permitted_fraction":
                1.0,

            "reason":
                "DUAL_ANGLE_ENVELOPE_ALLOW",
        }


    if (
        envelope_score
        >= LIMIT_SCORE_THRESHOLD
    ):

        return {
            "decision":
                "LIMIT",

            "permitted_fraction":
                LIMIT_CONTROL_FRACTION,

            "reason":
                "DUAL_ANGLE_ENVELOPE_LIMIT",
        }


    return {
        "decision":
            "HOLD",

        "permitted_fraction":
            0.0,

        "reason":
            "INSUFFICIENT_DUAL_ANGLE_STABILITY",
    }


# =========================================================
# APPLY CONTROL AUTHORITY
# =========================================================

def apply_price_envelope(
    current_price,
    proposed_price,
    permitted_fraction
):

    current_price = float(
        current_price
    )

    proposed_price = float(
        proposed_price
    )

    permitted_fraction = clamp(
        permitted_fraction
    )

    proposed_change = (
        proposed_price
        - current_price
    )

    permitted_change = (
        proposed_change
        * permitted_fraction
    )

    permitted_price = (
        current_price
        + permitted_change
    )

    return {
        "proposed_change":
            proposed_change,

        "permitted_change":
            permitted_change,

        "permitted_price":
            permitted_price,
    }


# =========================================================
# COMPLETE DUAL-ANGLE ENVELOPE
# =========================================================

def evaluate_dual_angle_envelope(
    observed_vector,
    current_state,
    current_price,
    proposed_price,
    event_age_seconds,
    constraints=None,
    coefficients=None,
    decay_rate=0.02,
    weights=None
):

    # -----------------------------------------------------
    # 1. Desired stabilization vector
    # -----------------------------------------------------

    constraint_result = (
        evaluate_constraints(
            current_state=
                current_state,

            constraints=
                constraints
        )
    )

    desired_vector = (
        constraint_result[
            "desired_stabilization_vector"
        ]
    )


    # -----------------------------------------------------
    # 2. Candidate control vector
    # -----------------------------------------------------

    control_result = (
        calculate_control_effect(
            current_price=
                current_price,

            proposed_price=
                proposed_price,

            coefficients=
                coefficients
        )
    )

    control_vector = (
        control_result[
            "operational_effect_vector"
        ]
    )


    # -----------------------------------------------------
    # 3. Dual-angle geometry
    # -----------------------------------------------------

    dual_angle = (
        evaluate_dual_angle_conflict(

            observed_vector=
                observed_vector,

            desired_vector=
                desired_vector,

            control_vector=
                control_vector
        )
    )

    state_conflict = (
        dual_angle[
            "state_conflict"
        ]
    )

    control_conflict = (
        dual_angle[
            "control_conflict"
        ]
    )


    # -----------------------------------------------------
    # 4. Transaction-event freshness
    # -----------------------------------------------------

    freshness = (
        calculate_freshness_from_age(
            event_age_seconds,
            decay_rate
        )
    )

    freshness_class = (
        classify_freshness(
            freshness
        )
    )


    # -----------------------------------------------------
    # 5. Constraint severity
    # -----------------------------------------------------

    severity = (
        calculate_constraint_severity(
            constraint_result
        )
    )


    # -----------------------------------------------------
    # 6. State divergence urgency
    # -----------------------------------------------------

    state_divergence = (
        calculate_state_divergence(
            state_conflict
        )
    )


    # -----------------------------------------------------
    # 7. Candidate control alignment
    # -----------------------------------------------------

    control_alignment = (
        calculate_control_alignment(
            control_conflict
        )
    )


    # -----------------------------------------------------
    # 8. Final dual-angle score
    # -----------------------------------------------------

    envelope_score = (
        calculate_dual_angle_score(

            control_alignment=
                control_alignment,

            freshness=
                freshness,

            severity=
                severity,

            state_divergence=
                state_divergence,

            weights=
                weights
        )
    )


    # -----------------------------------------------------
    # 9. Envelope decision
    # -----------------------------------------------------

    envelope = (
        determine_dual_angle_envelope(

            state_conflict=
                state_conflict,

            control_conflict=
                control_conflict,

            envelope_score=
                envelope_score
        )
    )


    # -----------------------------------------------------
    # 10. Apply permitted fraction
    # -----------------------------------------------------

    price_result = (
        apply_price_envelope(

            current_price=
                current_price,

            proposed_price=
                proposed_price,

            permitted_fraction=
                envelope[
                    "permitted_fraction"
                ]
        )
    )


    return {
        "observed_vector":
            observed_vector,

        "desired_vector":
            desired_vector,

        "control_vector":
            control_vector,

        "constraint_result":
            constraint_result,

        "control_result":
            control_result,

        "state_conflict":
            state_conflict,

        "control_conflict":
            control_conflict,

        "state_divergence":
            state_divergence,

        "control_alignment":
            control_alignment,

        "freshness":
            freshness,

        "freshness_class":
            freshness_class,

        "event_age_seconds":
            float(
                event_age_seconds
            ),

        "constraint_severity":
            severity,

        "envelope_score":
            envelope_score,

        "envelope_decision":
            envelope[
                "decision"
            ],

        "permitted_fraction":
            envelope[
                "permitted_fraction"
            ],

        "decision_reason":
            envelope[
                "reason"
            ],

        "proposed_price":
            float(
                proposed_price
            ),

        "permitted_price":
            price_result[
                "permitted_price"
            ],

        "proposed_price_change":
            price_result[
                "proposed_change"
            ],

        "permitted_price_change":
            price_result[
                "permitted_change"
            ],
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


def print_result(
    title,
    result
):

    print(
        "\n"
        + "=" * 82
    )

    print(title)

    print(
        "=" * 82
    )


    print("\nVECTORS")

    print(
        "Gobs  :",
        format_vector(
            result[
                "observed_vector"
            ]
        )
    )

    print(
        "Gdes  :",
        format_vector(
            result[
                "desired_vector"
            ]
        )
    )

    print(
        "Gctrl :",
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
        "\nTRANSACTIONAL STATE CONFLICT"
    )

    if (
        state[
            "angle_degrees"
        ]
        is None
    ):

        print(
            "Theta_state           : undefined"
        )

    else:

        print(
            f"Theta_state           : "
            f"{state['angle_degrees']:.4f} degrees"
        )

    print(
        f"State Class           : "
        f"{state['conflict_class']}"
    )

    print(
        f"State Divergence Ds   : "
        f"{result['state_divergence']:.6f}"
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
        "\nCONTROL CONFLICT"
    )

    if (
        control[
            "angle_degrees"
        ]
        is None
    ):

        print(
            "Theta_control         : undefined"
        )

    else:

        print(
            f"Theta_control         : "
            f"{control['angle_degrees']:.4f} degrees"
        )

    print(
        f"Control Class         : "
        f"{control['conflict_class']}"
    )

    print(
        f"Control Alignment Ac  : "
        f"{result['control_alignment']:.6f}"
    )


    # -----------------------------------------------------
    # OTHER COMPONENTS
    # -----------------------------------------------------

    print(
        "\nENVELOPE COMPONENTS"
    )

    print(
        f"Freshness Fc          : "
        f"{result['freshness']:.6f}"
        f" ({result['freshness_class']})"
    )

    print(
        f"Constraint Severity V : "
        f"{result['constraint_severity']:.6f}"
    )

    print(
        f"Envelope Score Se     : "
        f"{result['envelope_score']:.6f}"
    )


    # -----------------------------------------------------
    # AUTHORITY
    # -----------------------------------------------------

    print(
        "\nCONTROL AUTHORITY"
    )

    print(
        f"Decision              : "
        f"{result['envelope_decision']}"
    )

    print(
        f"Permitted Fraction    : "
        f"{result['permitted_fraction'] * 100:.1f}%"
    )

    print(
        f"Reason                : "
        f"{result['decision_reason']}"
    )

    print(
        f"Proposed Price        : "
        f"{result['proposed_price']:.2f}"
    )

    print(
        f"Permitted Price       : "
        f"{result['permitted_price']:.2f}"
    )

    print(
        "=" * 82
    )


# =========================================================
# CONTROLLED TESTS
# =========================================================

if __name__ == "__main__":

    stressed_state = {
        "demand_score":
            91.0,

        "inventory":
            39.0,

        "delivery_delay_minutes":
            41.0,
    }

    current_price = 25000.0


    # =====================================================
    # TEST 1
    #
    # Realistic last live stream:
    #
    # state deteriorating
    # +
    # corrective aligned control
    # +
    # fresh event
    # =====================================================

    test_1 = (
        evaluate_dual_angle_envelope(

            observed_vector=[
                0.0,
                0.01,
                -0.005,
                0.016667,
            ],

            current_state=
                stressed_state,

            current_price=
                current_price,

            proposed_price=
                26250.0,

            event_age_seconds=
                0.12
        )
    )

    print_result(
        "TEST 1 — DETERIORATING STATE + ALIGNED CONTROL + FRESH",
        test_1
    )


    # =====================================================
    # TEST 2
    #
    # Same deteriorating state,
    # but proposed control is opposing.
    #
    # MUST HOLD regardless of urgency.
    # =====================================================

    test_2 = (
        evaluate_dual_angle_envelope(

            observed_vector=[
                0.0,
                0.01,
                -0.005,
                0.016667,
            ],

            current_state=
                stressed_state,

            current_price=
                current_price,

            proposed_price=
                23750.0,

            event_age_seconds=
                0.12
        )
    )

    print_result(
        "TEST 2 — DETERIORATING STATE + OPPOSING CONTROL",
        test_2
    )


    # =====================================================
    # TEST 3
    #
    # State already moving toward stabilization.
    # Control also aligned.
    # =====================================================

    test_3 = (
        evaluate_dual_angle_envelope(

            observed_vector=[
                0.0,
                -0.15,
                0.08,
                -0.20,
            ],

            current_state={
                "demand_score":
                    90.0,

                "inventory":
                    40.0,

                "delivery_delay_minutes":
                    40.0,
            },

            current_price=
                current_price,

            proposed_price=
                26250.0,

            event_age_seconds=
                0.12
        )
    )

    print_result(
        "TEST 3 — STABILIZING STATE + ALIGNED CONTROL",
        test_3
    )


    # =====================================================
    # TEST 4
    #
    # Correct control direction but stale transaction.
    # =====================================================

    test_4 = (
        evaluate_dual_angle_envelope(

            observed_vector=[
                0.0,
                0.01,
                -0.005,
                0.016667,
            ],

            current_state=
                stressed_state,

            current_price=
                current_price,

            proposed_price=
                26250.0,

            event_age_seconds=
                60.0
        )
    )

    print_result(
        "TEST 4 — DETERIORATING STATE + ALIGNED CONTROL + STALE",
        test_4
    )


    # =====================================================
    # TEST 5
    #
    # No control direction.
    # =====================================================

    test_5 = (
        evaluate_dual_angle_envelope(

            observed_vector=[
                0.0,
                0.01,
                -0.005,
                0.016667,
            ],

            current_state=
                stressed_state,

            current_price=
                current_price,

            proposed_price=
                current_price,

            event_age_seconds=
                0.12
        )
    )

    print_result(
        "TEST 5 — NO CONTROL DIRECTION",
        test_5
    )


    # =====================================================
    # TEST 6
    #
    # No stabilization required.
    # =====================================================

    test_6 = (
        evaluate_dual_angle_envelope(

            observed_vector=[
                0.0,
                0.01,
                -0.005,
                0.01,
            ],

            current_state={
                "demand_score":
                    50.0,

                "inventory":
                    100.0,

                "delivery_delay_minutes":
                    15.0,
            },

            current_price=
                current_price,

            proposed_price=
                26250.0,

            event_age_seconds=
                0.12
        )
    )

    print_result(
        "TEST 6 — NO STABILIZATION REQUIRED",
        test_6
    )