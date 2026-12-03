import math
from datetime import datetime, timezone


# =========================================================
# ACAPA TRANSACTION EVENT FRESHNESS ENGINE
# =========================================================
#
# Purpose:
#
# Measure the freshness of a committed database transition
# when it is consumed by the asynchronous ACAPA pipeline.
#
# Event age:
#
#       L = processing_time - event_timestamp
#
# Freshness:
#
#       Fc = exp(-lambda_c * L)
#
# where:
#
#       Fc = transaction-event freshness
#       L  = event age in seconds
#
# IMPORTANT TERMINOLOGY:
#
# change_log.changed_at is treated as the transactional
# change/event timestamp.
#
# We do NOT claim that it is an exact physical PostgreSQL
# commit timestamp.
#
# =========================================================


DEFAULT_DECAY_RATE = 0.02

EPSILON = 1e-12


# ---------------------------------------------------------
# Timestamp conversion
# ---------------------------------------------------------

def parse_timestamp(value):

    if isinstance(value, datetime):
        dt = value

    elif isinstance(value, str):

        text = value.strip()

        # Support ISO strings ending in Z.
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"

        try:
            dt = datetime.fromisoformat(text)

        except ValueError as exc:

            raise ValueError(
                f"Invalid timestamp: {value}"
            ) from exc

    else:

        raise TypeError(
            "Timestamp must be a datetime or ISO-format string."
        )

    return dt


# ---------------------------------------------------------
# Make timestamp pairs compatible
# ---------------------------------------------------------

def make_compatible(
    event_time,
    processing_time
):

    event_time = parse_timestamp(
        event_time
    )

    processing_time = parse_timestamp(
        processing_time
    )

    event_aware = (
        event_time.tzinfo is not None
        and event_time.utcoffset() is not None
    )

    processing_aware = (
        processing_time.tzinfo is not None
        and processing_time.utcoffset() is not None
    )

    # If both are timezone-aware, convert both to UTC.
    if event_aware and processing_aware:

        return (
            event_time.astimezone(timezone.utc),
            processing_time.astimezone(timezone.utc),
        )

    # If both are naive, compare directly.
    if not event_aware and not processing_aware:

        return (
            event_time,
            processing_time,
        )

    # Mixed aware/naive timestamps are ambiguous.
    raise ValueError(
        "Cannot compare timezone-aware and timezone-naive timestamps."
    )


# ---------------------------------------------------------
# Event age
# ---------------------------------------------------------

def calculate_event_age_seconds(
    event_timestamp,
    processing_timestamp
):

    event_time, processing_time = (
        make_compatible(
            event_timestamp,
            processing_timestamp
        )
    )

    age_seconds = (
        processing_time - event_time
    ).total_seconds()

    # Clock precision or timestamp ordering should not
    # produce negative freshness ages.
    if age_seconds < 0:

        age_seconds = 0.0

    return age_seconds


# ---------------------------------------------------------
# Exponential freshness
# ---------------------------------------------------------

def calculate_freshness_from_age(
    age_seconds,
    decay_rate=DEFAULT_DECAY_RATE
):

    age_seconds = float(
        age_seconds
    )

    decay_rate = float(
        decay_rate
    )

    if age_seconds < 0:

        raise ValueError(
            "Age cannot be negative."
        )

    if decay_rate < 0:

        raise ValueError(
            "Decay rate cannot be negative."
        )

    freshness = math.exp(
        -decay_rate
        * age_seconds
    )

    return max(
        0.0,
        min(
            1.0,
            freshness
        )
    )


# ---------------------------------------------------------
# Freshness classification
# ---------------------------------------------------------

def classify_freshness(
    freshness
):

    # Prototype descriptive bands.
    # These will later be sensitivity-tested.

    if freshness >= 0.80:
        return "FRESH"

    if freshness >= 0.50:
        return "AGING"

    return "STALE"


# ---------------------------------------------------------
# Main evaluation
# ---------------------------------------------------------

def evaluate_event_freshness(
    event_timestamp,
    processing_timestamp=None,
    decay_rate=DEFAULT_DECAY_RATE
):

    event_time = parse_timestamp(
        event_timestamp
    )

    # If no processing timestamp is supplied,
    # generate one compatible with the event timestamp.

    if processing_timestamp is None:

        event_aware = (
            event_time.tzinfo is not None
            and event_time.utcoffset() is not None
        )

        if event_aware:

            processing_time = (
                datetime.now(
                    timezone.utc
                )
            )

        else:

            processing_time = (
                datetime.now()
            )

    else:

        processing_time = (
            parse_timestamp(
                processing_timestamp
            )
        )

    age_seconds = (
        calculate_event_age_seconds(
            event_time,
            processing_time
        )
    )

    freshness = (
        calculate_freshness_from_age(
            age_seconds,
            decay_rate
        )
    )

    freshness_class = (
        classify_freshness(
            freshness
        )
    )

    half_life_seconds = None

    if decay_rate > EPSILON:

        half_life_seconds = (
            math.log(2)
            / decay_rate
        )

    return {

        "event_timestamp":
            event_time,

        "processing_timestamp":
            processing_time,

        "event_age_seconds":
            age_seconds,

        "event_age_milliseconds":
            age_seconds * 1000.0,

        "decay_rate":
            decay_rate,

        "freshness":
            freshness,

        "freshness_class":
            freshness_class,

        "half_life_seconds":
            half_life_seconds,
    }


# ---------------------------------------------------------
# Display
# ---------------------------------------------------------

def print_freshness_result(
    title,
    result
):

    print("\n" + "=" * 72)
    print(title)
    print("=" * 72)

    print(
        f"Event Timestamp       : "
        f"{result['event_timestamp']}"
    )

    print(
        f"Processing Timestamp  : "
        f"{result['processing_timestamp']}"
    )

    print(
        f"Event Age             : "
        f"{result['event_age_seconds']:.6f} sec"
    )

    print(
        f"Event Age             : "
        f"{result['event_age_milliseconds']:.3f} ms"
    )

    print(
        f"Decay Rate            : "
        f"{result['decay_rate']:.6f} / sec"
    )

    print(
        f"Freshness Fc          : "
        f"{result['freshness']:.6f}"
    )

    print(
        f"Freshness Class       : "
        f"{result['freshness_class']}"
    )

    if (
        result["half_life_seconds"]
        is not None
    ):

        print(
            f"Freshness Half-Life   : "
            f"{result['half_life_seconds']:.3f} sec"
        )

    else:

        print(
            "Freshness Half-Life   : infinite"
        )

    print("=" * 72)


# =========================================================
# STANDALONE CONTROLLED TEST
# =========================================================

if __name__ == "__main__":

    base_time = datetime(
        2026,
        9,
        16,
        14,
        0,
        0
    )

    # -----------------------------------------------------
    # TEST 1 — Immediate processing
    # -----------------------------------------------------

    test_1 = evaluate_event_freshness(

        event_timestamp=
            base_time,

        processing_timestamp=
            datetime(
                2026,
                9,
                16,
                14,
                0,
                0,
                100000
            )
    )

    print_freshness_result(
        "TEST 1 — 100 ms EVENT AGE",
        test_1
    )


    # -----------------------------------------------------
    # TEST 2 — 5 seconds old
    # -----------------------------------------------------

    test_2 = evaluate_event_freshness(

        event_timestamp=
            base_time,

        processing_timestamp=
            datetime(
                2026,
                9,
                16,
                14,
                0,
                5
            )
    )

    print_freshness_result(
        "TEST 2 — 5 SECOND EVENT AGE",
        test_2
    )


    # -----------------------------------------------------
    # TEST 3 — 30 seconds old
    # -----------------------------------------------------

    test_3 = evaluate_event_freshness(

        event_timestamp=
            base_time,

        processing_timestamp=
            datetime(
                2026,
                9,
                16,
                14,
                0,
                30
            )
    )

    print_freshness_result(
        "TEST 3 — 30 SECOND EVENT AGE",
        test_3
    )


    # -----------------------------------------------------
    # TEST 4 — 60 seconds old
    # -----------------------------------------------------

    test_4 = evaluate_event_freshness(

        event_timestamp=
            base_time,

        processing_timestamp=
            datetime(
                2026,
                9,
                16,
                14,
                1,
                0
            )
    )

    print_freshness_result(
        "TEST 4 — 60 SECOND EVENT AGE",
        test_4
    )


    # -----------------------------------------------------
    # TEST 5 — 120 seconds old
    # -----------------------------------------------------

    test_5 = evaluate_event_freshness(

        event_timestamp=
            base_time,

        processing_timestamp=
            datetime(
                2026,
                9,
                16,
                14,
                2,
                0
            )
    )

    print_freshness_result(
        "TEST 5 — 120 SECOND EVENT AGE",
        test_5
    )