import math


# =========================================================
# ACAPA CONTROL-EFFECT ENGINE
# =========================================================
#
# Purpose:
#   Convert a proposed pricing control action into an
#   estimated operational-effect vector.
#
# Common vector order:
#
#   [PRICE EFFECT,
#    DEMAND EFFECT,
#    INVENTORY EFFECT,
#    DELIVERY EFFECT]
#
# IMPORTANT:
#   The coefficients below are prototype experimental
#   parameters. They are NOT learned price elasticities and
#   are NOT claimed as universal economic relationships.
#
# =========================================================


VECTOR_DIMENSIONS = [
    "price",
    "demand",
    "inventory",
    "delivery_delay",
]


# ---------------------------------------------------------
# Prototype control-effect coefficients
# ---------------------------------------------------------
#
# Interpretation for a positive relative price change:
#
# Price ↑
#   → demand pressure tends ↓
#   → inventory pressure tends improve ↑
#   → delivery pressure may improve ↓
#
# These coefficients define the magnitude of those effects
# in the normalized prototype effect space.
# ---------------------------------------------------------

DEFAULT_EFFECT_COEFFICIENTS = {

    "demand_effect": 1.0,

    "inventory_effect": 0.6,

    "delivery_effect": 0.4,
}


# ---------------------------------------------------------
# Helpers
# ---------------------------------------------------------

def safe_float(value, default=0.0):

    try:
        return float(value)

    except (TypeError, ValueError):
        return default


def vector_magnitude(vector):

    return math.sqrt(
        sum(
            value * value
            for value in vector
        )
    )


def normalize_vector(vector):

    magnitude = vector_magnitude(vector)

    if magnitude <= 1e-12:

        return [
            0.0
            for _ in vector
        ]

    return [
        value / magnitude
        for value in vector
    ]


def direction_label(value, epsilon=1e-12):

    if value > epsilon:
        return "INCREASE"

    if value < -epsilon:
        return "DECREASE"

    return "HOLD"


# ---------------------------------------------------------
# Relative price change
# ---------------------------------------------------------

def calculate_relative_price_change(
    current_price,
    proposed_price
):

    current_price = safe_float(
        current_price
    )

    proposed_price = safe_float(
        proposed_price
    )

    if current_price <= 0:

        raise ValueError(
            "Current price must be greater than zero."
        )

    return (
        proposed_price - current_price
    ) / current_price


# ---------------------------------------------------------
# Control-effect mapping
# ---------------------------------------------------------

def calculate_control_effect(
    current_price,
    proposed_price,
    coefficients=None
):

    if coefficients is None:
        coefficients = (
            DEFAULT_EFFECT_COEFFICIENTS
        )

    relative_price_change = (
        calculate_relative_price_change(
            current_price,
            proposed_price
        )
    )

    # -----------------------------------------------------
    # PRICE EFFECT
    #
    # Preserve the actual normalized direction of the
    # control action itself.
    # -----------------------------------------------------

    price_effect = relative_price_change


    # -----------------------------------------------------
    # DEMAND EFFECT
    #
    # Positive price movement is mapped to downward
    # demand pressure in this prototype model.
    # -----------------------------------------------------

    demand_effect = (
        -relative_price_change
        * coefficients["demand_effect"]
    )


    # -----------------------------------------------------
    # INVENTORY EFFECT
    #
    # Reduced demand pressure is mapped to improved
    # inventory preservation.
    # -----------------------------------------------------

    inventory_effect = (
        relative_price_change
        * coefficients["inventory_effect"]
    )


    # -----------------------------------------------------
    # DELIVERY EFFECT
    #
    # Reduced transactional demand pressure is mapped to
    # reduced delivery pressure.
    # -----------------------------------------------------

    delivery_effect = (
        -relative_price_change
        * coefficients["delivery_effect"]
    )


    control_vector = [

        price_effect,

        demand_effect,

        inventory_effect,

        delivery_effect,
    ]


    # -----------------------------------------------------
    # For comparison against Gdes, we also create an
    # operational-only vector.
    #
    # Gdes currently has no independent price target.
    # Therefore the direct price coordinate must not distort
    # the angular comparison.
    #
    # This vector contains only the projected operational
    # consequences of the pricing action.
    # -----------------------------------------------------

    operational_effect_vector = [

        0.0,

        demand_effect,

        inventory_effect,

        delivery_effect,
    ]


    normalized_control = (
        normalize_vector(
            control_vector
        )
    )

    normalized_operational_effect = (
        normalize_vector(
            operational_effect_vector
        )
    )


    return {

        "current_price":
            safe_float(current_price),

        "proposed_price":
            safe_float(proposed_price),

        "relative_price_change":
            relative_price_change,

        "price_change_percent":
            relative_price_change * 100.0,

        "control_action":
            direction_label(
                relative_price_change
            ),

        "coefficients":
            dict(coefficients),

        "control_effect_vector":
            control_vector,

        "operational_effect_vector":
            operational_effect_vector,

        "normalized_control_direction":
            normalized_control,

        "normalized_operational_direction":
            normalized_operational_effect,

        "control_magnitude":
            vector_magnitude(
                control_vector
            ),

        "operational_effect_magnitude":
            vector_magnitude(
                operational_effect_vector
            ),
    }


# ---------------------------------------------------------
# Display
# ---------------------------------------------------------

def print_control_effect(result):

    print("\n" + "=" * 70)
    print("ACAPA CONTROL-EFFECT EVALUATION")
    print("=" * 70)

    print(
        f"Current Price       : "
        f"{result['current_price']:.2f}"
    )

    print(
        f"Proposed Price      : "
        f"{result['proposed_price']:.2f}"
    )

    print(
        f"Price Change        : "
        f"{result['price_change_percent']:+.2f}%"
    )

    print(
        f"Control Action      : "
        f"{result['control_action']}"
    )

    print("\nPROTOTYPE EFFECT COEFFICIENTS")

    for name, value in (
        result["coefficients"].items()
    ):

        print(
            f"  {name:20s}: "
            f"{value:.4f}"
        )

    print("\nVector Order:")

    print(
        "[Price, Demand, Inventory, Delivery Delay]"
    )

    print("\nFull Control-Effect Vector:")

    print(
        [
            round(value, 6)
            for value in result[
                "control_effect_vector"
            ]
        ]
    )

    print("\nOperational Effect Vector:")

    print(
        [
            round(value, 6)
            for value in result[
                "operational_effect_vector"
            ]
        ]
    )

    print("\nNormalized Operational Direction:")

    print(
        [
            round(value, 6)
            for value in result[
                "normalized_operational_direction"
            ]
        ]
    )

    print(
        "\nOperational Effect Magnitude:"
    )

    print(
        f"{result['operational_effect_magnitude']:.6f}"
    )

    print("=" * 70)


# =========================================================
# STANDALONE CONTROLLED TEST
# =========================================================

if __name__ == "__main__":

    current_price = 25000.0

    print("\nTEST 1 — PRICE INCREASE")

    increase_result = (
        calculate_control_effect(
            current_price=current_price,
            proposed_price=26250.0
        )
    )

    print_control_effect(
        increase_result
    )


    print("\n\nTEST 2 — PRICE DECREASE")

    decrease_result = (
        calculate_control_effect(
            current_price=current_price,
            proposed_price=23750.0
        )
    )

    print_control_effect(
        decrease_result
    )


    print("\n\nTEST 3 — HOLD PRICE")

    hold_result = (
        calculate_control_effect(
            current_price=current_price,
            proposed_price=25000.0
        )
    )

    print_control_effect(
        hold_result
    )