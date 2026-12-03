import math
from datetime import datetime


# =========================================================
# ACAPA TRANSACTION GRADIENT ENGINE
# =========================================================
#
# Fixed vector order:
#
# [PRICE, DEMAND, INVENTORY, DELIVERY_DELAY]
#
# Every committed database transition is mapped into this
# common four-dimensional operational space.
#
# =========================================================


VECTOR_DIMENSIONS = [
    "price",
    "demand",
    "inventory",
    "delivery_delay",
]


# Reference ranges used for prototype normalization.
#
# These should later be made configurable/data-driven.
NORMALIZATION_RANGES = {
    "demand": 100.0,
    "inventory": 200.0,
    "delivery_delay": 60.0,
}


MIN_TIME_DELTA_MINUTES = 1.0 / 60.0
# Minimum = 1 second.
# Prevents division by extremely small time intervals.


# ---------------------------------------------------------
# Helpers
# ---------------------------------------------------------

def safe_float(value):
    if value is None:
        return None

    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def parse_timestamp(value):
    if value is None:
        return None

    if isinstance(value, datetime):
        return value

    try:
        return datetime.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None


def calculate_elapsed_minutes(old_time, new_time):
    old_timestamp = parse_timestamp(old_time)
    new_timestamp = parse_timestamp(new_time)

    if old_timestamp is None or new_timestamp is None:
        return None

    elapsed_seconds = (
        new_timestamp - old_timestamp
    ).total_seconds()

    if elapsed_seconds <= 0:
        return None

    elapsed_minutes = elapsed_seconds / 60.0

    return max(
        elapsed_minutes,
        MIN_TIME_DELTA_MINUTES
    )


def direction_label(value, epsilon=1e-12):
    if value > epsilon:
        return "INCREASING"

    if value < -epsilon:
        return "DECREASING"

    return "STABLE"


# ---------------------------------------------------------
# Dimension identification
# ---------------------------------------------------------

def identify_dimension(table_name, changed_fields):
    """
    Determine which ACAPA operational dimension changed.
    """

    if not changed_fields:
        return None

    fields = set(changed_fields.keys())

    if (
        table_name == "products"
        and "current_price" in fields
    ):
        return "price"

    if (
        table_name == "demand_metrics"
        and "demand_score" in fields
    ):
        return "demand"

    if (
        table_name == "inventory"
        and "stock_quantity" in fields
    ):
        return "inventory"

    if (
        table_name == "delivery_metrics"
        and "average_delay_minutes" in fields
    ):
        return "delivery_delay"

    return None


# ---------------------------------------------------------
# Extract values
# ---------------------------------------------------------

def extract_transition_values(
    dimension,
    old_data,
    new_data
):
    if dimension == "price":
        field = "current_price"

    elif dimension == "demand":
        field = "demand_score"

    elif dimension == "inventory":
        field = "stock_quantity"

    elif dimension == "delivery_delay":
        field = "average_delay_minutes"

    else:
        return None, None

    old_value = safe_float(
        old_data.get(field)
        if old_data else None
    )

    new_value = safe_float(
        new_data.get(field)
        if new_data else None
    )

    return old_value, new_value


# ---------------------------------------------------------
# Normalized transition
# ---------------------------------------------------------

def normalize_change(
    dimension,
    old_value,
    new_value
):
    """
    Convert raw changes into comparable dimensionless changes.
    """

    raw_change = new_value - old_value

    # Price uses relative change.
    if dimension == "price":

        if abs(old_value) < 1e-12:
            return 0.0

        return raw_change / abs(old_value)

    scale = NORMALIZATION_RANGES.get(dimension)

    if scale is None or scale <= 0:
        raise ValueError(
            f"Invalid normalization scale for {dimension}"
        )

    return raw_change / scale


# ---------------------------------------------------------
# Vector builder
# ---------------------------------------------------------

def build_gradient_vector(
    dimension,
    normalized_change,
    elapsed_minutes
):
    """
    Create a 4-dimensional gradient vector.

    Only the dimension affected by this transactional stream
    receives a non-zero value.
    """

    vector = [0.0, 0.0, 0.0, 0.0]

    index = VECTOR_DIMENSIONS.index(dimension)

    gradient_rate = (
        normalized_change / elapsed_minutes
    )

    vector[index] = gradient_rate

    return vector, gradient_rate


# ---------------------------------------------------------
# Vector magnitude
# ---------------------------------------------------------

def vector_magnitude(vector):
    return math.sqrt(
        sum(value * value for value in vector)
    )


# ---------------------------------------------------------
# Main transition conversion
# ---------------------------------------------------------

def transition_to_gradient(transition):
    """
    Convert a committed change_log transition into an ACAPA
    transactional gradient representation.
    """

    table_name = transition.get("table_name")
    operation_type = transition.get("operation_type")

    old_data = transition.get("old_data") or {}
    new_data = transition.get("new_data") or {}
    changed_fields = transition.get("changed_fields") or {}

    # Gradient calculations currently require OLD and NEW state.
    if operation_type != "UPDATE":
        return None

    dimension = identify_dimension(
        table_name,
        changed_fields
    )

    if dimension is None:
        return None

    old_value, new_value = extract_transition_values(
        dimension,
        old_data,
        new_data
    )

    if old_value is None or new_value is None:
        return None

    raw_change = new_value - old_value

    normalized_change = normalize_change(
        dimension,
        old_value,
        new_value
    )

    # Prefer row-level updated_at timestamps where available.
    old_time = old_data.get("updated_at")
    new_time = new_data.get("updated_at")

    elapsed_minutes = calculate_elapsed_minutes(
        old_time,
        new_time
    )

    # products currently does not update an updated_at field.
    # In that case we cannot claim a true rate-of-change.
    # We preserve the directional normalized transition instead.
    if elapsed_minutes is None:

        vector = [0.0, 0.0, 0.0, 0.0]

        index = VECTOR_DIMENSIONS.index(dimension)
        vector[index] = normalized_change

        gradient_rate = None
        time_basis = "DIRECTION_ONLY"

    else:

        vector, gradient_rate = build_gradient_vector(
            dimension,
            normalized_change,
            elapsed_minutes
        )

        time_basis = "RATE_PER_MINUTE"

    magnitude = vector_magnitude(vector)

    return {
        "change_id": transition.get("change_id"),
        "product_id": transition.get("record_id"),
        "table_name": table_name,
        "dimension": dimension,

        "old_value": old_value,
        "new_value": new_value,

        "raw_change": raw_change,
        "normalized_change": normalized_change,

        "elapsed_minutes": elapsed_minutes,
        "gradient_rate": gradient_rate,

        "direction": direction_label(
            normalized_change
        ),

        "gradient_vector": vector,
        "magnitude": magnitude,

        "time_basis": time_basis,

        "changed_at": transition.get("changed_at"),
    }


# ---------------------------------------------------------
# Display
# ---------------------------------------------------------

def print_gradient(result):
    if result is None:
        print(
            "Transition does not contain a supported "
            "ACAPA operational change."
        )
        return

    print("\n" + "=" * 65)
    print("ACAPA TRANSACTION GRADIENT")
    print("=" * 65)

    print(
        f"Change ID       : {result['change_id']}"
    )

    print(
        f"Product         : {result['product_id']}"
    )

    print(
        f"Dimension       : {result['dimension'].upper()}"
    )

    print(
        f"Transition      : "
        f"{result['old_value']} -> "
        f"{result['new_value']}"
    )

    print(
        f"Raw Change      : "
        f"{result['raw_change']:.6f}"
    )

    print(
        f"Normalized Δ    : "
        f"{result['normalized_change']:.6f}"
    )

    print(
        f"Direction       : "
        f"{result['direction']}"
    )

    if result["elapsed_minutes"] is not None:

        print(
            f"Elapsed Time    : "
            f"{result['elapsed_minutes']:.6f} min"
        )

        print(
            f"Gradient Rate   : "
            f"{result['gradient_rate']:.6f} / min"
        )

    else:

        print(
            "Elapsed Time    : unavailable"
        )

        print(
            "Gradient Rate   : direction-only"
        )

    print(
        "Vector Order     : "
        "[Price, Demand, Inventory, Delivery Delay]"
    )

    formatted_vector = [
        round(value, 6)
        for value in result["gradient_vector"]
    ]

    print(
        f"Gradient Vector : {formatted_vector}"
    )

    print(
        f"Magnitude       : "
        f"{result['magnitude']:.6f}"
    )

    print(
        f"Time Basis      : "
        f"{result['time_basis']}"
    )

    print("=" * 65)


# ---------------------------------------------------------
# Standalone test
# ---------------------------------------------------------

if __name__ == "__main__":

    sample_transition = {
        "change_id": 999,
        "table_name": "demand_metrics",
        "operation_type": "UPDATE",
        "record_id": 1,

        "old_data": {
            "product_id": 1,
            "demand_score": 75.0,
            "updated_at": "2026-09-16T13:10:53.114135",
        },

        "new_data": {
            "product_id": 1,
            "demand_score": 80.0,
            "updated_at": "2026-09-16T13:16:11.446254",
        },

        "changed_fields": {
            "demand_score": {
                "old": 75.0,
                "new": 80.0,
            }
        },

        "changed_at": "2026-09-16T13:16:11.446254",
    }

    result = transition_to_gradient(
        sample_transition
    )

    print_gradient(result)