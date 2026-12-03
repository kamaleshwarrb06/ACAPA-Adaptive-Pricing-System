import os
import json
import math
import time
import select
from datetime import datetime

import psycopg2
from dotenv import load_dotenv

from transaction_gradient_engine import transition_to_gradient
from transaction_stream_engine import TransactionStreamEngine
from constraint_target_engine import evaluate_constraints
from control_effect_engine import calculate_control_effect
from dual_angle_conflict_engine import evaluate_dual_angle_conflict
from commit_freshness_engine import evaluate_event_freshness
from dual_angle_envelope_engine import evaluate_dual_angle_envelope


# ============================================================
# ACAPA MODULE 14B.10
# FINAL LIVE DUAL-ANGLE TRANSACTIONAL STABILIZATION ENGINE
# ============================================================
#
# FINAL FROZEN ARCHITECTURE
#
# PostgreSQL COMMIT
#       ↓
# LISTEN / NOTIFY
#       ↓
# change_log transition
#       ↓
# transaction gradient
#       ↓
# rolling transaction stream
#       ↓
# Gobs
#       ↓
# current state → constraints → Gdes
#       ↓
# theta_state = angle(Gobs, Gdes)
#       ↓
# candidate price → Gctrl
#       ↓
# theta_control = angle(Gdes, Gctrl)
#       ↓
# transaction-event freshness Fc
#       ↓
# constraint severity V
#       ↓
# Se = 0.40 Ac + 0.25 Fc + 0.15 V + 0.20 Ds
#       ↓
# hard gates
#       ↓
# ALLOW / LIMIT / HOLD
#       ↓
# permitted price
#
#
# IMPORTANT:
# Automatic price execution remains DISABLED.
#
# This engine recommends / constrains a candidate operational
# price. It does not automatically UPDATE products.current_price.
#
# Prototype parameters remain experimental and are NOT claimed
# to be universally optimal.
# ============================================================


# ============================================================
# ENVIRONMENT
# ============================================================

load_dotenv()


DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "dbname": os.getenv("DB_NAME", "ACAPA_DB"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD") or os.getenv("ACAPA_DB_PASSWORD"),
}


# ============================================================
# ENGINE CONFIGURATION
# ============================================================

LISTEN_CHANNEL = "acapa_transition"

STREAM_WINDOW_SECONDS = 60

CANDIDATE_RELATIVE_PRICE_CHANGES = [
    -0.05,
    0.00,
    0.05,
]


# Frozen prototype weights from Module 14B.8B / 14B.9
DUAL_ANGLE_WEIGHTS = {
    "control_alignment": 0.40,
    "freshness": 0.25,
    "severity": 0.15,
    "state_divergence": 0.20,
}


# Prototype control-effect assumptions.
# These are NOT learned price elasticities.
CONTROL_EFFECT_COEFFICIENTS = {
    "demand_effect": 1.0,
    "inventory_effect": 0.6,
    "delivery_effect": 0.4,
}


EVENT_DECAY_RATE = 0.02


# ============================================================
# ROLLING TRANSACTION STREAM
# ============================================================

stream_engine = TransactionStreamEngine(
    window_seconds=STREAM_WINDOW_SECONDS
)


# ============================================================
# DATABASE
# ============================================================

def create_connection():
    if not DB_CONFIG["password"]:
        raise RuntimeError(
            "Database password is missing. Set DB_PASSWORD in the project .env file."
        )
    return psycopg2.connect(**DB_CONFIG)


# ============================================================
# FETCH CHANGE LOG
# ============================================================

def fetch_change_log(change_id):

    connection = None

    try:

        connection = create_connection()

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                change_id,
                table_name,
                operation_type,
                record_id,
                old_data,
                new_data,
                changed_at,
                changed_fields,
                change_summary
            FROM change_log
            WHERE change_id = %s
            """,
            (
                change_id,
            ),
        )

        row = cursor.fetchone()

        cursor.close()

        if row is None:
            return None

        return {
            "change_id": row[0],
            "table_name": row[1],
            "operation_type": row[2],
            "record_id": row[3],
            "old_data": row[4],
            "new_data": row[5],
            "changed_at": row[6],
            "changed_fields": row[7],
            "change_summary": row[8],
        }

    finally:

        if connection is not None:
            connection.close()


# ============================================================
# FETCH CURRENT PRODUCT STATE
# ============================================================

def fetch_current_product_state(product_id):

    connection = None

    try:

        connection = create_connection()

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                p.product_id,
                p.product_name,
                p.current_price,
                i.stock_quantity,
                d.demand_score,
                dm.average_delay_minutes
            FROM products p
            JOIN inventory i
                ON i.product_id = p.product_id
            JOIN demand_metrics d
                ON d.product_id = p.product_id
            JOIN delivery_metrics dm
                ON dm.product_id = p.product_id
            WHERE p.product_id = %s
            """,
            (
                product_id,
            ),
        )

        row = cursor.fetchone()

        cursor.close()

        if row is None:
            return None

        return {
            "product_id": int(row[0]),
            "product_name": row[1],
            "current_price": float(row[2]),
            "inventory": float(row[3]),
            "demand_score": float(row[4]),
            "delivery_delay_minutes": float(row[5]),
        }

    finally:

        if connection is not None:
            connection.close()


# ============================================================
# VECTOR HELPERS
# ============================================================

def vector_magnitude(vector):

    return math.sqrt(
        sum(
            float(value) ** 2
            for value in vector
        )
    )


def normalize_vector(vector):

    magnitude = vector_magnitude(
        vector
    )

    if magnitude <= 1e-12:

        return [
            0.0
            for _ in vector
        ]

    return [
        float(value) / magnitude
        for value in vector
    ]


def format_vector(vector):

    if vector is None:
        return "undefined"

    return (
        "["
        +
        ", ".join(
            f"{float(value):.6f}"
            for value in vector
        )
        +
        "]"
    )


def format_angle(angle):

    if angle is None:
        return "undefined"

    return f"{float(angle):.4f} degrees"


# ============================================================
# FLEXIBLE RESULT HELPERS
# ============================================================
#
# These helpers make the integration tolerant of harmless
# naming differences between the already validated modules.
# ============================================================

def get_first(mapping, keys, default=None):

    if not isinstance(mapping, dict):
        return default

    for key in keys:

        if key in mapping:
            return mapping[key]

    return default


def extract_desired_vector(constraint_result):

    vector = get_first(
        constraint_result,
        [
            "desired_stabilization_vector",
            "desired_vector",
            "g_des",
            "Gdes",
        ],
    )

    if vector is None:

        raise KeyError(
            "Could not locate desired stabilization vector "
            "inside constraint engine result."
        )

    return [
        float(value)
        for value in vector
    ]


def extract_control_vector(control_result):

    vector = get_first(
        control_result,
        [
            "operational_effect_vector",
            "control_vector",
            "g_ctrl",
            "Gctrl",
        ],
    )

    if vector is None:

        raise KeyError(
            "Could not locate operational control vector "
            "inside control-effect result."
        )

    return [
        float(value)
        for value in vector
    ]


def extract_angle(conflict_result):

    return get_first(
        conflict_result,
        [
            "angle_degrees",
            "angle",
            "theta",
        ],
    )


def extract_conflict_class(conflict_result):

    return get_first(
        conflict_result,
        [
            "conflict_class",
            "classification",
            "class",
            "status",
        ],
        "UNKNOWN",
    )


# ============================================================
# STREAM PROCESSING
# ============================================================

def add_gradient_to_stream(
    product_id,
    gradient_result,
    received_time
):

    # The validated TransactionStreamEngine handles its own
    # rolling 60-second event storage and pruning.
    stream_engine.add_gradient(
        gradient_result
    )


def build_observed_stream_vector(
    product_id,
    now
):

    snapshot = (
        stream_engine.get_stream_snapshot(
            product_id,
            reference_time=now,
        )
    )

    if snapshot is None:

        return {
            "product_id": product_id,
            "event_count": 0,
            "active_dimensions": [],
            "combined_gradient_vector": [
                0.0,
                0.0,
                0.0,
                0.0,
            ],
            "normalized_stream_direction": [
                0.0,
                0.0,
                0.0,
                0.0,
            ],
        }

    return snapshot


# ============================================================
# PRICE CANDIDATES
# ============================================================

def generate_candidate_prices(
    current_price
):

    candidates = []

    for relative_change in (
        CANDIDATE_RELATIVE_PRICE_CHANGES
    ):

        candidates.append(
            {
                "relative_change":
                    relative_change,

                "proposed_price":
                    current_price
                    * (
                        1.0
                        + relative_change
                    ),
            }
        )

    return candidates


# ============================================================
# DECISION RANKING
# ============================================================

def decision_rank(decision):

    ranks = {
        "HOLD": 0,
        "LIMIT": 1,
        "ALLOW": 2,
    }

    return ranks.get(
        decision,
        -1
    )


# ============================================================
# EVALUATE CANDIDATE CONTROLS
# ============================================================

def evaluate_candidates(
    observed_vector,
    state,
    event_age_seconds
):

    current_price = float(
        state[
            "current_price"
        ]
    )

    candidate_results = []

    for candidate in generate_candidate_prices(
        current_price
    ):

        proposed_price = float(
            candidate[
                "proposed_price"
            ]
        )

        # ----------------------------------------------------
        # Control effect
        # ----------------------------------------------------

        control_result = (
            calculate_control_effect(

                current_price=
                    current_price,

                proposed_price=
                    proposed_price,

                coefficients=
                    CONTROL_EFFECT_COEFFICIENTS,
            )
        )


        # ----------------------------------------------------
        # Final frozen dual-angle envelope
        # ----------------------------------------------------

        envelope_result = (
            evaluate_dual_angle_envelope(

                observed_vector=
                    observed_vector,

                current_state=
                    state,

                current_price=
                    current_price,

                proposed_price=
                    proposed_price,

                event_age_seconds=
                    event_age_seconds,

                coefficients=
                    CONTROL_EFFECT_COEFFICIENTS,

                decay_rate=
                    EVENT_DECAY_RATE,

                weights=
                    DUAL_ANGLE_WEIGHTS,
            )
        )


        # ----------------------------------------------------
        # Store candidate
        # ----------------------------------------------------

        candidate_results.append(
            {
                "relative_change":
                    candidate[
                        "relative_change"
                    ],

                "proposed_price":
                    proposed_price,

                "control_result":
                    control_result,

                "envelope_result":
                    envelope_result,
            }
        )

    return candidate_results


# ============================================================
# SELECT CONTROL RESULT
# ============================================================

def select_control_result(
    candidate_results
):

    if not candidate_results:
        return None

    # Prefer actual non-zero corrective actions when they are
    # authorized. HOLD is retained when no directional action
    # is permitted.
    nonzero_candidates = [
        candidate
        for candidate
        in candidate_results
        if abs(
            float(
                candidate[
                    "relative_change"
                ]
            )
        ) > 1e-12
    ]

    if nonzero_candidates:

        ranked = sorted(
            nonzero_candidates,
            key=lambda candidate: (
                decision_rank(
                    candidate[
                        "envelope_result"
                    ][
                        "envelope_decision"
                    ]
                ),
                float(
                    candidate[
                        "envelope_result"
                    ][
                        "envelope_score"
                    ]
                ),
            ),
            reverse=True,
        )

        best = ranked[0]

        if (
            best[
                "envelope_result"
            ][
                "envelope_decision"
            ]
            in {
                "ALLOW",
                "LIMIT",
            }
        ):

            return best


    # If no non-zero control is authorized,
    # select the explicit HOLD candidate.
    for candidate in candidate_results:

        if abs(
            float(
                candidate[
                    "relative_change"
                ]
            )
        ) <= 1e-12:

            return candidate


    # Defensive fallback.
    return candidate_results[0]


# ============================================================
# DISPLAY
# ============================================================

def display_integrated_result(
    change,
    gradient,
    freshness,
    stream_result,
    state,
    constraint_result,
    candidates,
    selected,
    total_work_ms
):

    print()
    print("=" * 92)

    print(
        "ACAPA FINAL LIVE DUAL-ANGLE TRANSACTIONAL STABILIZATION ENGINE"
    )

    print("=" * 92)


    # --------------------------------------------------------
    # TRANSACTION EVENT
    # --------------------------------------------------------

    print("\nTRANSACTION EVENT")

    print(
        f"Change ID             : "
        f"{change['change_id']}"
    )

    print(
        f"Table                 : "
        f"{change['table_name']}"
    )

    print(
        f"Operation             : "
        f"{change['operation_type']}"
    )

    print(
        f"Product ID            : "
        f"{change['record_id']}"
    )

    print(
        f"Event Timestamp       : "
        f"{change['changed_at']}"
    )


    # --------------------------------------------------------
    # FRESHNESS
    # --------------------------------------------------------

    freshness_value = get_first(
        freshness,
        [
            "freshness",
            "freshness_score",
            "freshness_weight",
        ],
        0.0,
    )

    freshness_class = get_first(
        freshness,
        [
            "freshness_class",
            "classification",
            "class",
        ],
        "UNKNOWN",
    )

    event_age_seconds = get_first(
        freshness,
        [
            "event_age_seconds",
            "age_seconds",
            "latency_seconds",
        ],
        0.0,
    )

    print("\nTRANSACTION-EVENT FRESHNESS")

    print(
        f"Event Age             : "
        f"{float(event_age_seconds) * 1000:.3f} ms"
    )

    print(
        f"Freshness Fc          : "
        f"{float(freshness_value):.6f}"
    )

    print(
        f"Freshness Class       : "
        f"{freshness_class}"
    )


    # --------------------------------------------------------
    # TRANSACTION GRADIENT
    # --------------------------------------------------------

    gradient_vector = get_first(
        gradient,
        [
            "gradient_vector",
            "vector",
        ],
        [
            0.0,
            0.0,
            0.0,
            0.0,
        ],
    )

    normalized_delta = get_first(
        gradient,
        [
            "normalized_delta",
            "normalized_change",
        ],
        0.0,
    )

    print("\nTRANSACTION GRADIENT")

    print(
        f"Dimension             : "
        f"{get_first(gradient, ['dimension'], 'UNKNOWN')}"
    )

    print(
        f"Normalized Delta      : "
        f"{float(normalized_delta):.6f}"
    )

    print(
        f"Gradient Vector       : "
        f"{format_vector(gradient_vector)}"
    )


    # --------------------------------------------------------
    # ROLLING STREAM
    # --------------------------------------------------------

    observed_vector = get_first(
        stream_result,
        [
            "combined_gradient_vector",
            "combined_vector",
            "stream_vector",
            "observed_vector",
        ],
        [
            0.0,
            0.0,
            0.0,
            0.0,
        ],
    )

    normalized_observed = get_first(
        stream_result,
        [
            "normalized_stream_direction",
            "normalized_direction",
            "normalized_vector",
        ],
        normalize_vector(
            observed_vector
        ),
    )

    event_count = get_first(
        stream_result,
        [
            "event_count",
            "events",
            "num_events",
        ],
        0,
    )

    active_dimensions = get_first(
        stream_result,
        [
            "active_dimensions",
            "dimensions",
        ],
        [],
    )

    print("\nROLLING TRANSACTION STREAM")

    print(
        f"Window                : "
        f"{STREAM_WINDOW_SECONDS} sec"
    )

    print(
        f"Events                : "
        f"{event_count}"
    )

    print(
        f"Active Dimensions     : "
        f"{active_dimensions}"
    )

    print(
        f"Gobs                  : "
        f"{format_vector(observed_vector)}"
    )

    print(
        f"Normalized Gobs       : "
        f"{format_vector(normalized_observed)}"
    )


    # --------------------------------------------------------
    # CURRENT STATE
    # --------------------------------------------------------

    print("\nCURRENT OPERATIONAL STATE")

    print(
        f"Product               : "
        f"{state['product_name']}"
    )

    print(
        f"Current Price         : "
        f"{state['current_price']:.2f}"
    )

    print(
        f"Demand                : "
        f"{state['demand_score']:.2f}"
    )

    print(
        f"Inventory             : "
        f"{state['inventory']:.2f}"
    )

    print(
        f"Delivery Delay        : "
        f"{state['delivery_delay_minutes']:.2f} min"
    )


    # --------------------------------------------------------
    # DESIRED STABILIZATION
    # --------------------------------------------------------

    desired_vector = extract_desired_vector(
        constraint_result
    )

    print("\nDESIRED STABILIZATION")

    print(
        f"Gdes                  : "
        f"{format_vector(desired_vector)}"
    )

    print(
        f"Normalized Gdes       : "
        f"{format_vector(normalize_vector(desired_vector))}"
    )


    # --------------------------------------------------------
    # CANDIDATE CONTROLS
    # --------------------------------------------------------

    print("\nDUAL-ANGLE CANDIDATE EVALUATION")

    for candidate in candidates:

        envelope = (
            candidate[
                "envelope_result"
            ]
        )

        control_result = (
            candidate[
                "control_result"
            ]
        )

        control_vector = (
            extract_control_vector(
                control_result
            )
        )

        state_conflict = (
            envelope[
                "state_conflict"
            ]
        )

        control_conflict = (
            envelope[
                "control_conflict"
            ]
        )

        theta_state = (
            extract_angle(
                state_conflict
            )
        )

        theta_control = (
            extract_angle(
                control_conflict
            )
        )

        state_class = (
            extract_conflict_class(
                state_conflict
            )
        )

        control_class = (
            extract_conflict_class(
                control_conflict
            )
        )

        print("-" * 92)

        print(
            f"Relative Price Change : "
            f"{candidate['relative_change'] * 100:+.1f}%"
        )

        print(
            f"Proposed Price        : "
            f"{candidate['proposed_price']:.2f}"
        )

        print(
            f"Gctrl                 : "
            f"{format_vector(control_vector)}"
        )

        print(
            f"Theta_state            : "
            f"{format_angle(theta_state)}"
        )

        print(
            f"State Class           : "
            f"{state_class}"
        )

        print(
            f"State Divergence Ds   : "
            f"{float(envelope['state_divergence']):.6f}"
        )

        print(
            f"Theta_control          : "
            f"{format_angle(theta_control)}"
        )

        print(
            f"Control Class         : "
            f"{control_class}"
        )

        print(
            f"Control Alignment Ac  : "
            f"{float(envelope['control_alignment']):.6f}"
        )

        print(
            f"Freshness Fc          : "
            f"{float(envelope['freshness']):.6f}"
        )

        print(
            f"Constraint Severity V : "
            f"{float(envelope['constraint_severity']):.6f}"
        )

        print(
            f"Envelope Score Se     : "
            f"{float(envelope['envelope_score']):.6f}"
        )

        print(
            f"Decision              : "
            f"{envelope['envelope_decision']}"
        )

        print(
            f"Permitted Fraction    : "
            f"{float(envelope['permitted_fraction']) * 100:.1f}%"
        )

        print(
            f"Permitted Price       : "
            f"{float(envelope['permitted_price']):.2f}"
        )

        print(
            f"Reason                : "
            f"{envelope['decision_reason']}"
        )


    # --------------------------------------------------------
    # FINAL SELECTED CONTROL
    # --------------------------------------------------------

    print("\n" + "=" * 92)

    print("FINAL STABILIZATION DECISION")

    print("=" * 92)

    if selected is None:

        print(
            "No candidate control result available."
        )

    else:

        envelope = (
            selected[
                "envelope_result"
            ]
        )

        print(
            f"Selected Change       : "
            f"{selected['relative_change'] * 100:+.1f}%"
        )

        print(
            f"Proposed Price        : "
            f"{selected['proposed_price']:.2f}"
        )

        print(
            f"Decision              : "
            f"{envelope['envelope_decision']}"
        )

        print(
            f"Permitted Fraction    : "
            f"{float(envelope['permitted_fraction']) * 100:.1f}%"
        )

        print(
            f"Permitted Price       : "
            f"{float(envelope['permitted_price']):.2f}"
        )

        print(
            f"Envelope Score        : "
            f"{float(envelope['envelope_score']):.6f}"
        )

        print(
            f"Reason                : "
            f"{envelope['decision_reason']}"
        )


    print(
        f"\nTotal Engine Work     : "
        f"{total_work_ms:.3f} ms"
    )

    print(
        "Automatic DB Action   : DISABLED"
    )

    print(
        "Current DB price was NOT modified."
    )

    print("=" * 92)
    print()


# ============================================================
# PROCESS POSTGRESQL NOTIFICATION
# ============================================================

def process_notification(
    notification
):

    work_start = time.perf_counter()

    processing_time = datetime.now()

    try:

        payload = json.loads(
            notification.payload
        )

        change_id = payload.get(
            "change_id"
        )

        if change_id is None:

            print(
                "Notification ignored: "
                "missing change_id."
            )

            return


        # ----------------------------------------------------
        # Fetch committed transition
        # ----------------------------------------------------

        change = fetch_change_log(
            change_id
        )

        if change is None:

            print(
                f"Change {change_id} "
                f"not found in change_log."
            )

            return


        # ----------------------------------------------------
        # Only supported operational dimensions are processed
        # ----------------------------------------------------

        supported_tables = {
            "products",
            "demand_metrics",
            "inventory",
            "delivery_metrics",
        }

        if (
            change[
                "table_name"
            ]
            not in supported_tables
        ):

            print(
                f"Change {change_id} ignored: "
                f"table {change['table_name']} "
                f"is not part of the stabilization vector."
            )

            return


        # ----------------------------------------------------
        # Transaction gradient
        # ----------------------------------------------------

        gradient = (
            transition_to_gradient(
                change
            )
        )

        if gradient is None:

            print(
                f"Change {change_id} did not "
                f"produce a usable gradient."
            )

            return


        product_id = int(
            change[
                "record_id"
            ]
        )


        # ----------------------------------------------------
        # Transaction-event freshness
        # ----------------------------------------------------

        freshness = (
            evaluate_event_freshness(

                event_timestamp=
                    change[
                        "changed_at"
                    ],

                processing_timestamp=
                    processing_time,

                decay_rate=
                    EVENT_DECAY_RATE,
            )
        )


        event_age_seconds = get_first(
            freshness,
            [
                "event_age_seconds",
                "age_seconds",
                "latency_seconds",
            ],
            0.0,
        )


        # ----------------------------------------------------
        # Add transition to rolling stream
        # ----------------------------------------------------

        add_gradient_to_stream(

            product_id=
                product_id,

            gradient_result=
                gradient,

            received_time=
                processing_time,
        )


        # ----------------------------------------------------
        # Build Gobs
        # ----------------------------------------------------

        stream_result = (
            build_observed_stream_vector(

                product_id=
                    product_id,

                now=
                    processing_time,
            )
        )


        observed_vector = get_first(
            stream_result,
            [
                "combined_gradient_vector",
                "combined_vector",
                "stream_vector",
                "observed_vector",
            ],
        )

        if observed_vector is None:

            raise KeyError(
                "Could not locate observed stream vector "
                "inside TransactionStreamEngine snapshot."
            )


        # ----------------------------------------------------
        # Current operational state
        # ----------------------------------------------------

        state = (
            fetch_current_product_state(
                product_id
            )
        )

        if state is None:

            print(
                f"Current state unavailable "
                f"for product {product_id}."
            )

            return


        # ----------------------------------------------------
        # Constraint engine → Gdes
        # ----------------------------------------------------

        constraint_result = (
            evaluate_constraints(
                state
            )
        )


        # ----------------------------------------------------
        # Candidate controls → Gctrl → dual angles → envelope
        # ----------------------------------------------------

        candidates = (
            evaluate_candidates(

                observed_vector=
                    observed_vector,

                state=
                    state,

                event_age_seconds=
                    float(
                        event_age_seconds
                    ),
            )
        )


        # ----------------------------------------------------
        # Select best permitted control
        # ----------------------------------------------------

        selected = (
            select_control_result(
                candidates
            )
        )


        # ----------------------------------------------------
        # Total work
        # ----------------------------------------------------

        total_work_ms = (
            time.perf_counter()
            - work_start
        ) * 1000.0


        # ----------------------------------------------------
        # Display
        # ----------------------------------------------------

        display_integrated_result(

            change=
                change,

            gradient=
                gradient,

            freshness=
                freshness,

            stream_result=
                stream_result,

            state=
                state,

            constraint_result=
                constraint_result,

            candidates=
                candidates,

            selected=
                selected,

            total_work_ms=
                total_work_ms,
        )


    except Exception as error:

        print()
        print("=" * 92)

        print(
            "ERROR PROCESSING TRANSACTION EVENT"
        )

        print(
            f"{type(error).__name__}: "
            f"{error}"
        )

        print("=" * 92)
        print()


# ============================================================
# MAIN LISTENER
# ============================================================

def run_engine():

    print("=" * 92)

    print(
        "ACAPA FINAL LIVE DUAL-ANGLE TRANSACTIONAL "
        "STABILIZATION ENGINE"
    )

    print("=" * 92)

    print(
        f"Stream Window         : "
        f"{STREAM_WINDOW_SECONDS} seconds"
    )

    print(
        "Envelope Weights      : "
        "Ac=0.40, Fc=0.25, V=0.15, Ds=0.20"
    )

    print(
        "Authority Thresholds  : "
        "LIMIT=0.60, ALLOW=0.80"
    )

    print(
        "Automatic DB Action   : DISABLED"
    )

    print(
        f"Listening Channel     : "
        f"{LISTEN_CHANNEL}"
    )

    print("=" * 92)


    connection = None
    cursor = None

    try:

        connection = create_connection()

        connection.set_isolation_level(
            psycopg2.extensions.ISOLATION_LEVEL_AUTOCOMMIT
        )

        cursor = connection.cursor()

        cursor.execute(
            f"LISTEN {LISTEN_CHANNEL};"
        )

        print()
        print(
            "Engine started successfully."
        )

        print(
            "Waiting for committed PostgreSQL "
            "state transitions..."
        )

        print(
            "Press Ctrl+C to stop."
        )

        print()


        while True:

            readable, _, _ = select.select(
                [
                    connection,
                ],
                [],
                [],
                5.0,
            )

            if not readable:
                continue

            connection.poll()

            while connection.notifies:

                notification = (
                    connection.notifies.pop(0)
                )

                process_notification(
                    notification
                )


    except KeyboardInterrupt:

        print()
        print(
            "Stopping ACAPA dual-angle engine..."
        )


    except Exception as error:

        print()
        print(
            "ENGINE ERROR:"
        )

        print(
            f"{type(error).__name__}: "
            f"{error}"
        )


    finally:

        if cursor is not None:

            try:
                cursor.close()
            except Exception:
                pass

        if connection is not None:

            try:
                connection.close()
            except Exception:
                pass

        print(
            "Engine stopped."
        )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    run_engine()