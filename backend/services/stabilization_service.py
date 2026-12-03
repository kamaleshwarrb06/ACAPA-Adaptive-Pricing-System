"""
ACAPA Module 18B — Transactional Stabilization Web Service
Reuses existing Module 14B source code from D:\\ACAPA\\src without duplicating mathematics.
Provides deterministic rolling transaction stream reconstruction, constraint evaluation,
dual-angle geometry, and control envelope decisions.
"""

import os
import sys
from datetime import datetime, timezone
import math

# Add src/ to sys.path to import existing Module 14B engines
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(CURRENT_DIR)
BASE_DIR = os.path.dirname(BACKEND_DIR)
SRC_DIR = os.path.join(BASE_DIR, "src")

if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

# Module 14B imports
from transaction_gradient_engine import transition_to_gradient, VECTOR_DIMENSIONS
from transaction_stream_engine import TransactionStreamEngine
from constraint_target_engine import evaluate_constraints, DEFAULT_CONSTRAINTS
from control_effect_engine import calculate_control_effect, DEFAULT_EFFECT_COEFFICIENTS
from commit_freshness_engine import evaluate_event_freshness, DEFAULT_DECAY_RATE
from dual_angle_conflict_engine import evaluate_dual_angle_conflict
from dual_angle_envelope_engine import evaluate_dual_angle_envelope, DEFAULT_WEIGHTS
from transactional_stabilization_engine import decision_rank, select_control_result

DUAL_ANGLE_WEIGHTS = DEFAULT_WEIGHTS

from database import get_db_cursor


def serialize_datetime(dt):
    """Safely formats datetime to ISO-8601 string for JSON serialization."""
    if dt is None:
        return None
    if isinstance(dt, datetime):
        return dt.isoformat()
    return str(dt)


def ensure_changed_fields(change_row: dict) -> dict:
    """
    If changed_fields is missing or null, synthesize field diff from old_data and new_data
    so transition_to_gradient can identify dimensions reliably.
    """
    row = dict(change_row)
    if not row.get("changed_fields") and row.get("old_data") and row.get("new_data"):
        old_d = row["old_data"] if isinstance(row["old_data"], dict) else {}
        new_d = row["new_data"] if isinstance(row["new_data"], dict) else {}
        diff = {}
        all_keys = set(old_d.keys()).union(set(new_d.keys()))
        for k in all_keys:
            if old_d.get(k) != new_d.get(k):
                diff[k] = {"old": old_d.get(k), "new": new_d.get(k)}
        row["changed_fields"] = diff
    return row


def fetch_current_product_state(product_id: int) -> dict | None:
    """
    Retrieves live operational state from PostgreSQL for the specified product.
    """
    with get_db_cursor() as cur:
        cur.execute(
            """
            SELECT
                p.product_id,
                p.product_name,
                p.current_price,
                i.stock_quantity AS inventory,
                d.demand_score,
                dm.average_delay_minutes AS delivery_delay_minutes,
                p.created_at
            FROM products p
            JOIN inventory i ON i.product_id = p.product_id
            JOIN demand_metrics d ON d.product_id = p.product_id
            JOIN delivery_metrics dm ON dm.product_id = p.product_id
            WHERE p.product_id = %s
            """,
            (product_id,)
        )
        row = cur.fetchone()
        if not row:
            return None
        return {
            "product_id": int(row["product_id"]),
            "product_name": str(row["product_name"]),
            "current_price": float(row["current_price"]),
            "inventory": float(row["inventory"]),
            "demand_score": float(row["demand_score"]),
            "delivery_delay_minutes": float(row["delivery_delay_minutes"]),
        }


def fetch_product_change_log(product_id: int, limit: int = 50) -> list[dict]:
    """
    Fetches committed change_log records relevant to a product.
    """
    with get_db_cursor() as cur:
        cur.execute(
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
            WHERE (
                (table_name = 'products' AND record_id = %s)
                OR (old_data->>'product_id' = %s::text)
                OR (new_data->>'product_id' = %s::text)
            )
            ORDER BY changed_at DESC, change_id DESC
            LIMIT %s
            """,
            (product_id, str(product_id), str(product_id), limit)
        )
        rows = cur.fetchall()
        return [dict(r) for r in rows]


def reconstruct_rolling_stream(product_id: int, window_seconds: int = 60, reference_time: datetime | None = None):
    """
    Reconstructs the active rolling transaction stream from PostgreSQL change_log records.
    Deterministic across FastAPI restarts.
    """
    if reference_time is None:
        reference_time = datetime.now()

    raw_changes = fetch_product_change_log(product_id, limit=60)
    valid_gradients = []

    for change in raw_changes:
        prepared_change = ensure_changed_fields(change)
        gradient = transition_to_gradient(prepared_change)
        if gradient is not None:
            # Preserve change metadata
            gradient["table_name"] = change.get("table_name")
            gradient["operation_type"] = change.get("operation_type")
            gradient["change_summary"] = change.get("change_summary")
            valid_gradients.append(gradient)

    # Initialize a temporary TransactionStreamEngine
    stream_engine = TransactionStreamEngine(window_seconds=window_seconds)

    # Ingest in chronological order (oldest first)
    for g in reversed(valid_gradients):
        stream_engine.add_gradient(g)

    # Snapshot at reference_time
    snapshot = stream_engine.get_stream_snapshot(product_id, reference_time=reference_time)
    if snapshot is None:
        snapshot = {
            "product_id": product_id,
            "window_seconds": window_seconds,
            "event_count": 0,
            "active_dimensions": [],
            "dimension_movement": {dim: 0.0 for dim in VECTOR_DIMENSIONS},
            "combined_gradient_vector": [0.0, 0.0, 0.0, 0.0],
            "normalized_stream_direction": [0.0, 0.0, 0.0, 0.0],
            "events": []
        }

    # Evaluate event freshness of the most recent committed transaction
    latest_freshness = None
    if valid_gradients:
        latest_event = valid_gradients[0]
        event_time = latest_event.get("changed_at")
        try:
            latest_freshness = evaluate_event_freshness(
                event_timestamp=event_time,
                processing_timestamp=reference_time,
                decay_rate=DEFAULT_DECAY_RATE
            )
        except Exception:
            latest_freshness = None

    if latest_freshness is None:
        latest_freshness = {
            "event_timestamp": None,
            "processing_timestamp": reference_time,
            "event_age_seconds": 0.0,
            "event_age_milliseconds": 0.0,
            "decay_rate": DEFAULT_DECAY_RATE,
            "freshness": 1.0,
            "freshness_class": "NO_RECENT_EVENTS",
            "half_life_seconds": math.log(2) / DEFAULT_DECAY_RATE
        }

    return snapshot, valid_gradients, latest_freshness


def evaluate_product_stabilization(product_id: int, window_seconds: int = 60) -> dict:
    """
    Performs complete transactional stabilization evaluation for a product (Module 18B).
    """
    state = fetch_current_product_state(product_id)
    if state is None:
        raise ValueError(f"Product with ID {product_id} not found in database.")

    ref_time = datetime.now()
    snapshot, valid_gradients, freshness = reconstruct_rolling_stream(
        product_id,
        window_seconds=window_seconds,
        reference_time=ref_time
    )

    observed_vector = snapshot.get("combined_gradient_vector", [0.0, 0.0, 0.0, 0.0])
    event_age_seconds = freshness.get("event_age_seconds", 0.0)

    # 1. Operational Constraints & G_des
    constraint_state = {
        "demand": state["demand_score"],
        "inventory": state["inventory"],
        "delivery_delay": state["delivery_delay_minutes"]
    }
    constraint_result = evaluate_constraints(constraint_state)
    desired_vector = constraint_result["desired_stabilization_vector"]

    # 2. Evaluate the Three Prototype Candidate Controls: -5%, HOLD, +5%
    candidate_specs = [
        {"label": "-5% Candidate", "relative_change": -0.05},
        {"label": "HOLD", "relative_change": 0.00},
        {"label": "+5% Candidate", "relative_change": 0.05}
    ]

    candidate_results = []
    raw_engine_candidates = []

    current_price = state["current_price"]

    for spec in candidate_specs:
        rel_change = spec["relative_change"]
        proposed_price = round(current_price * (1.0 + rel_change), 4)

        control_res = calculate_control_effect(
            current_price=current_price,
            proposed_price=proposed_price,
            coefficients=DEFAULT_EFFECT_COEFFICIENTS
        )

        envelope_res = evaluate_dual_angle_envelope(
            observed_vector=observed_vector,
            current_state=constraint_state,
            current_price=current_price,
            proposed_price=proposed_price,
            event_age_seconds=event_age_seconds,
            coefficients=DEFAULT_EFFECT_COEFFICIENTS,
            decay_rate=DEFAULT_DECAY_RATE,
            weights=DUAL_ANGLE_WEIGHTS
        )

        raw_candidate = {
            "relative_change": rel_change,
            "proposed_price": proposed_price,
            "control_result": control_res,
            "envelope_result": envelope_res
        }
        raw_engine_candidates.append(raw_candidate)

        state_conflict = envelope_res["state_conflict"]
        control_conflict = envelope_res["control_conflict"]

        card_entry = {
            "label": spec["label"],
            "proposed_price": proposed_price,
            "relative_change": rel_change,
            "price_change_percent": round(rel_change * 100.0, 2),
            "control_vector": control_res["control_effect_vector"],
            "operational_effect_vector": control_res["operational_effect_vector"],
            "theta_state": state_conflict.get("angle_degrees"),
            "theta_control": control_conflict.get("angle_degrees"),
            "state_conflict_class": state_conflict.get("conflict_class"),
            "control_conflict_class": control_conflict.get("conflict_class"),
            "state_divergence": round(float(envelope_res.get("state_divergence", 0.0)), 4),
            "control_alignment": round(float(envelope_res.get("control_alignment", 0.0)), 4),
            "freshness": round(float(envelope_res.get("freshness", 0.0)), 4),
            "freshness_class": envelope_res.get("freshness_class"),
            "constraint_severity": round(float(envelope_res.get("constraint_severity", 0.0)), 4),
            "envelope_score": round(float(envelope_res.get("envelope_score", 0.0)), 4),
            "envelope_decision": envelope_res.get("envelope_decision"),
            "permitted_fraction": envelope_res.get("permitted_fraction", 0.0),
            "authority_percentage": round(envelope_res.get("permitted_fraction", 0.0) * 100.0, 1),
            "permitted_price": round(float(envelope_res.get("permitted_price", current_price)), 4),
            "hard_gate": envelope_res.get("reason", "NONE"),
            "is_selected": False
        }
        candidate_results.append(card_entry)

    # 3. Deterministic Selection
    selected_raw = select_control_result(raw_engine_candidates)
    selected_candidate = None

    if selected_raw:
        sel_rel = selected_raw["relative_change"]
        for c in candidate_results:
            if abs(c["relative_change"] - sel_rel) < 1e-6:
                c["is_selected"] = True
                selected_candidate = c
                break

    if selected_candidate is None and candidate_results:
        candidate_results[1]["is_selected"] = True
        selected_candidate = candidate_results[1]

    # Clean serialized freshness
    freshness_serialized = dict(freshness)
    freshness_serialized["event_timestamp"] = serialize_datetime(freshness_serialized.get("event_timestamp"))
    freshness_serialized["processing_timestamp"] = serialize_datetime(freshness_serialized.get("processing_timestamp"))

    # Clean serialized stream snapshot events
    cleaned_snapshot_events = []
    for ev in snapshot.get("events", []):
        ev_clean = dict(ev)
        ev_clean["changed_at"] = serialize_datetime(ev_clean.get("changed_at"))
        cleaned_snapshot_events.append(ev_clean)
    snapshot["events"] = cleaned_snapshot_events

    return {
        "product_id": state["product_id"],
        "product_name": state["product_name"],
        "current_state": {
            "current_price": state["current_price"],
            "demand_score": state["demand_score"],
            "inventory": state["inventory"],
            "delivery_delay_minutes": state["delivery_delay_minutes"]
        },
        "stream_snapshot": {
            "window_seconds": snapshot["window_seconds"],
            "event_count": snapshot["event_count"],
            "active_dimensions": snapshot["active_dimensions"],
            "combined_gradient_vector": snapshot["combined_gradient_vector"],
            "normalized_stream_direction": snapshot["normalized_stream_direction"],
            "dimension_movement": snapshot["dimension_movement"],
            "events": snapshot["events"]
        },
        "constraint_result": {
            "demand_evaluation": constraint_result["demand_evaluation"],
            "inventory_evaluation": constraint_result["inventory_evaluation"],
            "delivery_evaluation": constraint_result["delivery_evaluation"],
            "violated_constraints": constraint_result["violated_constraints"],
            "requires_stabilization": constraint_result["requires_stabilization"],
            "desired_stabilization_vector": constraint_result["desired_stabilization_vector"],
            "normalized_desired_direction": constraint_result["normalized_desired_direction"],
            "stabilization_magnitude": constraint_result["stabilization_magnitude"],
            "severity_score": round(float(constraint_result["stabilization_magnitude"]), 4),
            "thresholds_used": DEFAULT_CONSTRAINTS
        },
        "freshness": freshness_serialized,
        "candidate_controls": candidate_results,
        "selected_candidate": selected_candidate,
        "automatic_database_action": False,
        "operator_notice": "Decision-support only — automatic price execution disabled."
    }


def get_stabilization_summary() -> list[dict]:
    """
    Returns compact transactional stabilization summaries across all active products.
    """
    with get_db_cursor() as cur:
        cur.execute("SELECT product_id FROM products ORDER BY product_id ASC")
        rows = cur.fetchall()
        product_ids = [r["product_id"] for r in rows]

    summaries = []
    for pid in product_ids:
        try:
            analysis = evaluate_product_stabilization(pid, window_seconds=60)
            sel = analysis.get("selected_candidate") or {}
            c_res = analysis.get("constraint_result") or {}
            s_snap = analysis.get("stream_snapshot") or {}

            summaries.append({
                "product_id": pid,
                "product_name": analysis["product_name"],
                "current_price": analysis["current_state"]["current_price"],
                "demand_score": analysis["current_state"]["demand_score"],
                "inventory": analysis["current_state"]["inventory"],
                "delivery_delay_minutes": analysis["current_state"]["delivery_delay_minutes"],
                "has_constraint_violations": bool(c_res.get("violated_constraints")),
                "violated_constraints": c_res.get("violated_constraints", []),
                "constraint_severity": c_res.get("severity_score", 0.0),
                "active_window_event_count": s_snap.get("event_count", 0),
                "combined_gradient_vector": s_snap.get("combined_gradient_vector", [0.0, 0.0, 0.0, 0.0]),
                "selected_candidate_label": sel.get("label", "HOLD"),
                "proposed_price": sel.get("proposed_price", analysis["current_state"]["current_price"]),
                "envelope_decision": sel.get("envelope_decision", "HOLD"),
                "authority_percentage": sel.get("authority_percentage", 0.0),
                "permitted_price": sel.get("permitted_price", analysis["current_state"]["current_price"]),
                "envelope_score": sel.get("envelope_score", 0.0),
                "hard_gate": sel.get("hard_gate", "NONE"),
                "freshness_class": analysis["freshness"].get("freshness_class", "UNKNOWN"),
                "automatic_database_action": False
            })
        except Exception as e:
            summaries.append({
                "product_id": pid,
                "error": str(e)
            })

    return summaries


def get_product_events(product_id: int, limit: int = 30) -> dict:
    """
    Returns recent transaction events and calculated gradients for a product.
    """
    state = fetch_current_product_state(product_id)
    if state is None:
        raise ValueError(f"Product with ID {product_id} not found.")

    raw_changes = fetch_product_change_log(product_id, limit=limit)
    ref_time = datetime.now()
    events_out = []

    for change in raw_changes:
        prep_change = ensure_changed_fields(change)
        gradient = transition_to_gradient(prep_change)

        event_ts = change.get("changed_at")
        freshness_info = None
        if event_ts:
            try:
                freshness_info = evaluate_event_freshness(
                    event_timestamp=event_ts,
                    processing_timestamp=ref_time,
                    decay_rate=DEFAULT_DECAY_RATE
                )
            except Exception:
                freshness_info = None

        # Determine changed field name
        field_changed = None
        old_val = None
        new_val = None
        cf = prep_change.get("changed_fields") or {}
        if cf and isinstance(cf, dict):
            field_changed = list(cf.keys())[0] if cf else None
            if field_changed and isinstance(cf.get(field_changed), dict):
                old_val = cf[field_changed].get("old")
                new_val = cf[field_changed].get("new")

        is_active_window = bool(
            freshness_info
            and freshness_info.get("event_age_seconds") is not None
            and freshness_info.get("event_age_seconds") <= 60.0
        )

        if gradient is not None:
            events_out.append({
                "change_id": change.get("change_id"),
                "table_name": change.get("table_name"),
                "operation_type": change.get("operation_type"),
                "changed_field": field_changed or gradient.get("dimension"),
                "old_value": gradient.get("old_value") if gradient.get("old_value") is not None else old_val,
                "new_value": gradient.get("new_value") if gradient.get("new_value") is not None else new_val,
                "transaction_event_timestamp": serialize_datetime(event_ts),
                "event_age_seconds": round(freshness_info.get("event_age_seconds", 0.0), 3) if freshness_info else None,
                "event_age_milliseconds": round(freshness_info.get("event_age_milliseconds", 0.0), 1) if freshness_info else None,
                "freshness_score": round(freshness_info.get("freshness", 0.0), 4) if freshness_info else None,
                "freshness_class": freshness_info.get("freshness_class") if freshness_info else "UNKNOWN",
                "is_in_active_window": is_active_window,
                "dimension": gradient.get("dimension"),
                "direction": gradient.get("direction"),
                "gradient_rate": gradient.get("gradient_rate"),
                "gradient_vector": gradient.get("gradient_vector"),
                "magnitude": round(gradient.get("magnitude", 0.0), 4),
                "normalized_change": gradient.get("normalized_change"),
                "time_basis": gradient.get("time_basis")
            })
        else:
            # Unusable gradient (e.g. non-operational update)
            events_out.append({
                "change_id": change.get("change_id"),
                "table_name": change.get("table_name"),
                "operation_type": change.get("operation_type"),
                "changed_field": field_changed or "non_operational",
                "old_value": old_val,
                "new_value": new_val,
                "transaction_event_timestamp": serialize_datetime(event_ts),
                "event_age_seconds": round(freshness_info.get("event_age_seconds", 0.0), 3) if freshness_info else None,
                "event_age_milliseconds": round(freshness_info.get("event_age_milliseconds", 0.0), 1) if freshness_info else None,
                "freshness_score": round(freshness_info.get("freshness", 0.0), 4) if freshness_info else None,
                "freshness_class": freshness_info.get("freshness_class") if freshness_info else "UNKNOWN",
                "is_in_active_window": is_active_window,
                "dimension": None,
                "direction": "SKIPPED",
                "gradient_rate": None,
                "gradient_vector": [0.0, 0.0, 0.0, 0.0],
                "magnitude": 0.0,
                "normalized_change": 0.0,
                "time_basis": "NO_OPERATIONAL_GRADIENT"
            })

    active_window_events = [e for e in events_out if e.get("is_in_active_window")]
    historical_events = [e for e in events_out if not e.get("is_in_active_window")]

    return {
        "product_id": state["product_id"],
        "product_name": state["product_name"],
        "window_seconds": 60,
        "active_window_event_count": len(active_window_events),
        "active_window_events": active_window_events,
        "historical_events": historical_events,
        "total_events_retrieved": len(events_out),
        "events": events_out
    }


def simulate_control_candidate(product_id: int, proposed_price: float) -> dict:
    """
    Read-only simulation evaluating an arbitrary candidate price against live constraints,
    observed transaction stream, and the Module 14B stability envelope.
    NEVER modifies PostgreSQL products.current_price.
    """
    if proposed_price <= 0:
        raise ValueError("Proposed price must be greater than zero.")

    state = fetch_current_product_state(product_id)
    if state is None:
        raise ValueError(f"Product with ID {product_id} not found in database.")

    ref_time = datetime.now()
    snapshot, valid_gradients, freshness = reconstruct_rolling_stream(
        product_id,
        window_seconds=60,
        reference_time=ref_time
    )

    observed_vector = snapshot.get("combined_gradient_vector", [0.0, 0.0, 0.0, 0.0])
    event_age_seconds = freshness.get("event_age_seconds", 0.0)

    constraint_state = {
        "demand": state["demand_score"],
        "inventory": state["inventory"],
        "delivery_delay": state["delivery_delay_minutes"]
    }

    current_price = state["current_price"]
    relative_price_change = (proposed_price - current_price) / current_price

    control_res = calculate_control_effect(
        current_price=current_price,
        proposed_price=proposed_price,
        coefficients=DEFAULT_EFFECT_COEFFICIENTS
    )

    envelope_res = evaluate_dual_angle_envelope(
        observed_vector=observed_vector,
        current_state=constraint_state,
        current_price=current_price,
        proposed_price=proposed_price,
        event_age_seconds=event_age_seconds,
        coefficients=DEFAULT_EFFECT_COEFFICIENTS,
        decay_rate=DEFAULT_DECAY_RATE,
        weights=DUAL_ANGLE_WEIGHTS
    )

    state_conflict = envelope_res["state_conflict"]
    control_conflict = envelope_res["control_conflict"]

    return {
        "simulation_mode": True,
        "automatic_database_action": False,
        "simulation_notice": "Simulation only — no database price update is performed.",
        "product_id": state["product_id"],
        "product_name": state["product_name"],
        "current_price": current_price,
        "proposed_price": round(proposed_price, 4),
        "relative_price_change": round(relative_price_change, 6),
        "price_change_percent": round(relative_price_change * 100.0, 2),
        "control_action": control_res.get("control_action", "HOLD"),
        "control_vector": control_res["control_effect_vector"],
        "operational_effect_vector": control_res["operational_effect_vector"],
        "theta_state": state_conflict.get("angle_degrees"),
        "theta_control": control_conflict.get("angle_degrees"),
        "state_conflict_class": state_conflict.get("conflict_class"),
        "control_conflict_class": control_conflict.get("conflict_class"),
        "state_divergence": round(float(envelope_res.get("state_divergence", 0.0)), 4),
        "control_alignment": round(float(envelope_res.get("control_alignment", 0.0)), 4),
        "freshness": round(float(envelope_res.get("freshness", 0.0)), 4),
        "freshness_class": envelope_res.get("freshness_class"),
        "constraint_severity": round(float(envelope_res.get("constraint_severity", 0.0)), 4),
        "envelope_score": round(float(envelope_res.get("envelope_score", 0.0)), 4),
        "envelope_decision": envelope_res.get("envelope_decision"),
        "permitted_fraction": envelope_res.get("permitted_fraction", 0.0),
        "authority_percentage": round(envelope_res.get("permitted_fraction", 0.0) * 100.0, 1),
        "permitted_price": round(float(envelope_res.get("permitted_price", current_price)), 4),
        "hard_gate": envelope_res.get("reason", "NONE"),
        "simulated_at": ref_time.isoformat()
    }
