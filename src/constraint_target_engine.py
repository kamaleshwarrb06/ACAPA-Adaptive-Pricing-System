import math


# =========================================================
# ACAPA CONSTRAINT / TARGET ENGINE
# =========================================================
#
# Purpose:
#   Evaluate the current operational state against configured
#   operating constraints and derive an independent desired
#   stabilization direction.
#
# Common vector order:
#
#   [PRICE EFFECT,
#    DEMAND EFFECT,
#    INVENTORY EFFECT,
#    DELIVERY EFFECT]
#
# IMPORTANT:
#   These prototype thresholds are configurable experimental
#   parameters. They are NOT claimed as universally optimal.
#
# =========================================================


VECTOR_DIMENSIONS = [
    "price",
    "demand",
    "inventory",
    "delivery_delay",
]


# ---------------------------------------------------------
# Prototype operating constraints
# ---------------------------------------------------------

DEFAULT_CONSTRAINTS = {

    # Demand above this level produces
    # downward corrective demand pressure.
    "max_demand": 70.0,

    # Inventory below this level requires
    # upward corrective inventory movement.
    "min_inventory": 60.0,

    # Delay above this level requires
    # downward corrective delay movement.
    "max_delivery_delay": 25.0,
}


# ---------------------------------------------------------
# Normalization scales
# ---------------------------------------------------------

NORMALIZATION_RANGES = {
    "demand": 100.0,
    "inventory": 200.0,
    "delivery_delay": 60.0,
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


# ---------------------------------------------------------
# Demand constraint
# ---------------------------------------------------------

def evaluate_demand(
    current_demand,
    max_demand
):

    current_demand = safe_float(
        current_demand
    )

    max_demand = safe_float(
        max_demand
    )

    violation = max(
        0.0,
        current_demand - max_demand
    )

    if violation <= 0:

        return {
            "violated": False,
            "violation": 0.0,
            "desired_change": 0.0,
            "direction": "STABLE",
        }

    normalized_violation = (
        violation
        / NORMALIZATION_RANGES["demand"]
    )

    # Demand is too high.
    # Desired corrective movement is downward.
    desired_change = -normalized_violation

    return {
        "violated": True,
        "violation": violation,
        "desired_change": desired_change,
        "direction": "DECREASE",
    }


# ---------------------------------------------------------
# Inventory constraint
# ---------------------------------------------------------

def evaluate_inventory(
    current_inventory,
    min_inventory
):

    current_inventory = safe_float(
        current_inventory
    )

    min_inventory = safe_float(
        min_inventory
    )

    violation = max(
        0.0,
        min_inventory - current_inventory
    )

    if violation <= 0:

        return {
            "violated": False,
            "violation": 0.0,
            "desired_change": 0.0,
            "direction": "STABLE",
        }

    normalized_violation = (
        violation
        / NORMALIZATION_RANGES["inventory"]
    )

    # Inventory is too low.
    # Desired corrective movement is upward.
    desired_change = normalized_violation

    return {
        "violated": True,
        "violation": violation,
        "desired_change": desired_change,
        "direction": "INCREASE",
    }


# ---------------------------------------------------------
# Delivery-delay constraint
# ---------------------------------------------------------

def evaluate_delivery_delay(
    current_delay,
    max_delay
):

    current_delay = safe_float(
        current_delay
    )

    max_delay = safe_float(
        max_delay
    )

    violation = max(
        0.0,
        current_delay - max_delay
    )

    if violation <= 0:

        return {
            "violated": False,
            "violation": 0.0,
            "desired_change": 0.0,
            "direction": "STABLE",
        }

    normalized_violation = (
        violation
        / NORMALIZATION_RANGES[
            "delivery_delay"
        ]
    )

    # Delay is too high.
    # Desired corrective movement is downward.
    desired_change = -normalized_violation

    return {
        "violated": True,
        "violation": violation,
        "desired_change": desired_change,
        "direction": "DECREASE",
    }


# ---------------------------------------------------------
# Main constraint evaluation
# ---------------------------------------------------------

def evaluate_constraints(
    current_state,
    constraints=None
):

    if constraints is None:
        constraints = DEFAULT_CONSTRAINTS

    demand = safe_float(
        current_state.get("demand_score")
    )

    inventory = safe_float(
        current_state.get("inventory")
    )

    delivery_delay = safe_float(
        current_state.get(
            "delivery_delay_minutes"
        )
    )

    demand_result = evaluate_demand(
        demand,
        constraints["max_demand"]
    )

    inventory_result = evaluate_inventory(
        inventory,
        constraints["min_inventory"]
    )

    delivery_result = evaluate_delivery_delay(
        delivery_delay,
        constraints[
            "max_delivery_delay"
        ]
    )

    # -----------------------------------------------------
    # Build desired stabilization vector
    #
    # Order:
    # [Price, Demand, Inventory, Delivery Delay]
    #
    # Price = 0 here because the constraint engine determines
    # the required operational stabilization direction.
    # The pricing/control layer is evaluated separately.
    # -----------------------------------------------------

    desired_vector = [

        0.0,

        demand_result[
            "desired_change"
        ],

        inventory_result[
            "desired_change"
        ],

        delivery_result[
            "desired_change"
        ],
    ]

    normalized_direction = normalize_vector(
        desired_vector
    )

    magnitude = vector_magnitude(
        desired_vector
    )

    violated_constraints = []

    if demand_result["violated"]:
        violated_constraints.append(
            "DEMAND_HIGH"
        )

    if inventory_result["violated"]:
        violated_constraints.append(
            "INVENTORY_LOW"
        )

    if delivery_result["violated"]:
        violated_constraints.append(
            "DELIVERY_DELAY_HIGH"
        )

    requires_stabilization = (
        len(violated_constraints) > 0
    )

    return {

        "current_state": {
            "demand": demand,
            "inventory": inventory,
            "delivery_delay":
                delivery_delay,
        },

        "constraints": {
            "max_demand":
                constraints["max_demand"],

            "min_inventory":
                constraints["min_inventory"],

            "max_delivery_delay":
                constraints[
                    "max_delivery_delay"
                ],
        },

        "demand_evaluation":
            demand_result,

        "inventory_evaluation":
            inventory_result,

        "delivery_evaluation":
            delivery_result,

        "violated_constraints":
            violated_constraints,

        "requires_stabilization":
            requires_stabilization,

        "desired_stabilization_vector":
            desired_vector,

        "normalized_desired_direction":
            normalized_direction,

        "stabilization_magnitude":
            magnitude,
    }


# ---------------------------------------------------------
# Display
# ---------------------------------------------------------

def print_constraint_result(result):

    print("\n" + "=" * 70)
    print("ACAPA CONSTRAINT / TARGET EVALUATION")
    print("=" * 70)

    state = result["current_state"]
    constraints = result["constraints"]

    print("\nCURRENT STATE")

    print(
        f"Demand Score       : "
        f"{state['demand']:.2f}"
    )

    print(
        f"Inventory          : "
        f"{state['inventory']:.2f}"
    )

    print(
        f"Delivery Delay     : "
        f"{state['delivery_delay']:.2f} min"
    )

    print("\nOPERATING CONSTRAINTS")

    print(
        f"Demand <=          : "
        f"{constraints['max_demand']:.2f}"
    )

    print(
        f"Inventory >=       : "
        f"{constraints['min_inventory']:.2f}"
    )

    print(
        f"Delivery Delay <=  : "
        f"{constraints['max_delivery_delay']:.2f} min"
    )

    print("\nCONSTRAINT STATUS")

    print(
        f"Demand             : "
        f"{result['demand_evaluation']}"
    )

    print(
        f"Inventory          : "
        f"{result['inventory_evaluation']}"
    )

    print(
        f"Delivery Delay     : "
        f"{result['delivery_evaluation']}"
    )

    print(
        "\nViolated Constraints:"
    )

    if result["violated_constraints"]:

        for violation in (
            result["violated_constraints"]
        ):

            print(
                f"  - {violation}"
            )

    else:

        print(
            "  None"
        )

    print(
        "\nRequires Stabilization : "
        f"{result['requires_stabilization']}"
    )

    print(
        "\nVector Order:"
    )

    print(
        "[Price, Demand, Inventory, Delivery Delay]"
    )

    print(
        "\nDesired Stabilization Vector:"
    )

    print(
        [
            round(value, 6)
            for value in result[
                "desired_stabilization_vector"
            ]
        ]
    )

    print(
        "\nNormalized Desired Direction:"
    )

    print(
        [
            round(value, 6)
            for value in result[
                "normalized_desired_direction"
            ]
        ]
    )

    print(
        "\nStabilization Magnitude:"
    )

    print(
        f"{result['stabilization_magnitude']:.6f}"
    )

    print("=" * 70)


# =========================================================
# STANDALONE TEST
# =========================================================

if __name__ == "__main__":

    # Controlled stressed state
    sample_state = {

        "demand_score": 85.0,

        "inventory": 30.0,

        "delivery_delay_minutes": 40.0,
    }

    result = evaluate_constraints(
        sample_state
    )

    print_constraint_result(
        result
    )