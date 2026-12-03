from collections import defaultdict, deque
from datetime import datetime, timedelta
import math


# =========================================================
# ACAPA TRANSACTIONAL STREAM ENGINE
# =========================================================
#
# Purpose:
#   Maintain a short rolling window of committed transactional
#   gradients for each product.
#
# Vector order:
#   [Price, Demand, Inventory, Delivery Delay]
#
# =========================================================


VECTOR_DIMENSIONS = [
    "price",
    "demand",
    "inventory",
    "delivery_delay",
]


DEFAULT_WINDOW_SECONDS = 60


class TransactionStreamEngine:

    def __init__(
        self,
        window_seconds=DEFAULT_WINDOW_SECONDS
    ):
        self.window_seconds = window_seconds

        # product_id -> deque(events)
        self.streams = defaultdict(deque)


    # -----------------------------------------------------
    # Timestamp handling
    # -----------------------------------------------------

    @staticmethod
    def _parse_timestamp(value):

        if isinstance(value, datetime):
            return value

        if value is None:
            return datetime.now()

        try:
            return datetime.fromisoformat(str(value))
        except (TypeError, ValueError):
            return datetime.now()


    # -----------------------------------------------------
    # Remove expired events
    # -----------------------------------------------------

    def _prune(
        self,
        product_id,
        reference_time
    ):

        events = self.streams[product_id]

        cutoff = (
            reference_time
            - timedelta(
                seconds=self.window_seconds
            )
        )

        while events:

            event_time = self._parse_timestamp(
                events[0]["changed_at"]
            )

            if event_time >= cutoff:
                break

            events.popleft()


    # -----------------------------------------------------
    # Add committed gradient
    # -----------------------------------------------------

    def add_gradient(self, gradient_result):

        if gradient_result is None:
            return None

        product_id = gradient_result.get(
            "product_id"
        )

        if product_id is None:
            return None

        event_time = self._parse_timestamp(
            gradient_result.get("changed_at")
        )

        event = {
            "change_id":
                gradient_result.get("change_id"),

            "product_id":
                product_id,

            "dimension":
                gradient_result.get("dimension"),

            "direction":
                gradient_result.get("direction"),

            "normalized_change":
                gradient_result.get(
                    "normalized_change",
                    0.0
                ),

            "gradient_rate":
                gradient_result.get(
                    "gradient_rate"
                ),

            "gradient_vector":
                list(
                    gradient_result.get(
                        "gradient_vector",
                        [0.0, 0.0, 0.0, 0.0]
                    )
                ),

            "magnitude":
                gradient_result.get(
                    "magnitude",
                    0.0
                ),

            "changed_at":
                event_time,

            "time_basis":
                gradient_result.get(
                    "time_basis"
                ),
        }

        self.streams[product_id].append(
            event
        )

        self._prune(
            product_id,
            event_time
        )

        return self.get_stream_snapshot(
            product_id,
            event_time
        )


    # -----------------------------------------------------
    # Get active events
    # -----------------------------------------------------

    def get_events(
        self,
        product_id,
        reference_time=None
    ):

        if reference_time is None:
            reference_time = datetime.now()

        reference_time = self._parse_timestamp(
            reference_time
        )

        self._prune(
            product_id,
            reference_time
        )

        return list(
            self.streams[product_id]
        )


    # -----------------------------------------------------
    # Build combined vector
    # -----------------------------------------------------

    def build_combined_vector(
        self,
        product_id,
        reference_time=None
    ):

        events = self.get_events(
            product_id,
            reference_time
        )

        combined = [
            0.0,
            0.0,
            0.0,
            0.0
        ]

        for event in events:

            vector = event[
                "gradient_vector"
            ]

            for i in range(4):
                combined[i] += vector[i]

        return combined


    # -----------------------------------------------------
    # Build dimension movement map
    # -----------------------------------------------------

    def build_dimension_map(
        self,
        product_id,
        reference_time=None
    ):

        events = self.get_events(
            product_id,
            reference_time
        )

        movement = {
            dimension: 0.0
            for dimension in VECTOR_DIMENSIONS
        }

        for event in events:

            dimension = event["dimension"]

            # Use normalized transition movement for
            # directional aggregation. This avoids mixing
            # RATE_PER_MINUTE and DIRECTION_ONLY magnitudes.
            movement[dimension] += event[
                "normalized_change"
            ]

        return movement


    # -----------------------------------------------------
    # Normalize combined direction
    # -----------------------------------------------------

    @staticmethod
    def normalize_vector(vector):

        magnitude = math.sqrt(
            sum(
                value * value
                for value in vector
            )
        )

        if magnitude <= 1e-12:
            return [
                0.0
                for _ in vector
            ]

        return [
            value / magnitude
            for value in vector
        ]


    # -----------------------------------------------------
    # Snapshot
    # -----------------------------------------------------

    def get_stream_snapshot(
        self,
        product_id,
        reference_time=None
    ):

        events = self.get_events(
            product_id,
            reference_time
        )

        combined_vector = (
            self.build_combined_vector(
                product_id,
                reference_time
            )
        )

        dimension_map = (
            self.build_dimension_map(
                product_id,
                reference_time
            )
        )

        normalized_direction = (
            self.normalize_vector(
                combined_vector
            )
        )

        active_dimensions = [
            dimension
            for dimension, value
            in dimension_map.items()
            if abs(value) > 1e-12
        ]

        return {
            "product_id": product_id,

            "window_seconds":
                self.window_seconds,

            "event_count":
                len(events),

            "active_dimensions":
                active_dimensions,

            "dimension_movement":
                dimension_map,

            "combined_gradient_vector":
                combined_vector,

            "normalized_stream_direction":
                normalized_direction,

            "events":
                events,
        }


# =========================================================
# DISPLAY
# =========================================================

def print_stream_snapshot(snapshot):

    print("\n" + "=" * 70)
    print("ACAPA TRANSACTIONAL STREAM SNAPSHOT")
    print("=" * 70)

    print(
        f"Product          : "
        f"{snapshot['product_id']}"
    )

    print(
        f"Window           : "
        f"{snapshot['window_seconds']} seconds"
    )

    print(
        f"Events           : "
        f"{snapshot['event_count']}"
    )

    print(
        f"Active Dimensions: "
        f"{snapshot['active_dimensions']}"
    )

    print("\nDIMENSION MOVEMENT")

    for dimension, value in (
        snapshot[
            "dimension_movement"
        ].items()
    ):

        print(
            f"  {dimension:16s}: "
            f"{value:+.6f}"
        )

    print(
        "\nCombined Gradient Vector:"
    )

    print(
        [
            round(value, 6)
            for value in snapshot[
                "combined_gradient_vector"
            ]
        ]
    )

    print(
        "\nNormalized Stream Direction:"
    )

    print(
        [
            round(value, 6)
            for value in snapshot[
                "normalized_stream_direction"
            ]
        ]
    )

    print("=" * 70)


# =========================================================
# STANDALONE CONTROLLED TEST
# =========================================================

if __name__ == "__main__":

    engine = TransactionStreamEngine(
        window_seconds=60
    )

    test_gradients = [

        {
            "change_id": 1001,
            "product_id": 1,
            "dimension": "demand",
            "direction": "INCREASING",
            "normalized_change": 0.20,
            "gradient_rate": 0.04,
            "gradient_vector": [
                0.0,
                0.04,
                0.0,
                0.0
            ],
            "magnitude": 0.04,
            "changed_at":
                "2026-09-16T14:00:00",
            "time_basis":
                "RATE_PER_MINUTE",
        },

        {
            "change_id": 1002,
            "product_id": 1,
            "dimension": "inventory",
            "direction": "DECREASING",
            "normalized_change": -0.15,
            "gradient_rate": -0.03,
            "gradient_vector": [
                0.0,
                0.0,
                -0.03,
                0.0
            ],
            "magnitude": 0.03,
            "changed_at":
                "2026-09-16T14:00:05",
            "time_basis":
                "RATE_PER_MINUTE",
        },

        {
            "change_id": 1003,
            "product_id": 1,
            "dimension":
                "delivery_delay",
            "direction": "INCREASING",
            "normalized_change": 0.10,
            "gradient_rate": 0.02,
            "gradient_vector": [
                0.0,
                0.0,
                0.0,
                0.02
            ],
            "magnitude": 0.02,
            "changed_at":
                "2026-09-16T14:00:10",
            "time_basis":
                "RATE_PER_MINUTE",
        },
    ]

    snapshot = None

    for gradient in test_gradients:
        snapshot = engine.add_gradient(
            gradient
        )

    print_stream_snapshot(snapshot)