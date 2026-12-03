import React, { useEffect, useState } from 'react';
import {
  Shield,
  Activity,
  AlertTriangle,
  Play,
  RotateCcw,
  Sliders,
  Database,
  Info,
  ChevronDown,
  ChevronUp,
  HelpCircle
} from 'lucide-react';
import {
  getProductStabilization,
  getProductEvents,
  simulateControlCandidate,
} from '../api';
import DualAngleVisualizer from '../components/DualAngleVisualizer';
import ControlCandidateCard from '../components/ControlCandidateCard';
import TransactionStreamTable from '../components/TransactionStreamTable';

export default function StabilizationPage({ refreshTrigger }) {
  const [selectedProductId, setSelectedProductId] = useState(1);
  const [stabilizationData, setStabilizationData] = useState(null);
  const [eventsData, setEventsData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Simulator state
  const [simPrice, setSimPrice] = useState('');
  const [simLoading, setSimLoading] = useState(false);
  const [simResult, setSimResult] = useState(null);
  const [simError, setSimError] = useState(null);

  // Collapsible states
  const [showTechnicalDetails, setShowTechnicalDetails] = useState(false);
  const [showHistoryTable, setShowHistoryTable] = useState(true);

  // Available products list for selector
  const productsList = [
    { id: 1, name: 'Smartphone' },
    { id: 2, name: 'Laptop' },
    { id: 3, name: 'Headphones' },
  ];

  const humanize = (val) => {
    if (!val) return '';
    const map = {
      INVENTORY_LOW: 'Low Inventory',
      DELIVERY_HIGH: 'High Delivery Delay',
      DEMAND_HIGH: 'High Demand',
      NO_OBSERVED_MOVEMENT: 'No Recent Movement',
      NO_CONTROL_DIRECTION: 'No Control Direction',
      PARTIAL_DIVERGENCE: 'Partial Divergence',
      PARTIAL_CONFLICT: 'Partial Conflict',
      ORTHOGONAL_CONFLICT: 'Orthogonal Conflict',
      OPPOSING_CONTROL: 'Opposing Control',
      STABILIZING: 'Stabilizing',
      ALIGNED: 'Aligned',
      STALE: 'Stale',
      FRESH: 'Fresh',
      AGING: 'Aging',
      ALLOW: 'Allow',
      LIMIT: 'Limit',
      HOLD: 'Hold',
    };
    return map[val] || val.replace(/_/g, ' ').toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase());
  };

  // Load data whenever selectedProductId or refreshTrigger changes
  useEffect(() => {
    let isMounted = true;
    setLoading(true);
    setError(null);
    setSimResult(null);
    setSimError(null);

    Promise.all([
      getProductStabilization(selectedProductId, 60),
      getProductEvents(selectedProductId, 25),
    ])
      .then(([stab, evts]) => {
        if (!isMounted) return;
        setStabilizationData(stab);
        setEventsData(evts?.events || []);
        if (stab?.current_state?.current_price) {
          setSimPrice(String(stab.current_state.current_price));
        }
        setLoading(false);
      })
      .catch((err) => {
        if (!isMounted) return;
        console.error('Failed to load stabilization data:', err);
        setError(err.message || 'Failed to connect to backend stabilization service.');
        setLoading(false);
      });

    return () => {
      isMounted = false;
    };
  }, [selectedProductId, refreshTrigger]);

  // Handle running candidate simulation
  const handleRunSimulation = (e) => {
    if (e) e.preventDefault();
    const priceVal = parseFloat(simPrice);
    if (isNaN(priceVal) || priceVal <= 0) {
      setSimError('Please enter a valid price greater than 0.');
      return;
    }

    setSimLoading(true);
    setSimError(null);

    simulateControlCandidate(selectedProductId, priceVal)
      .then((res) => {
        setSimResult(res);
        setSimLoading(false);
      })
      .catch((err) => {
        setSimError(err.message || 'Simulation request failed.');
        setSimLoading(false);
      });
  };

  const handleQuickDelta = (pct) => {
    if (!stabilizationData?.current_state?.current_price) return;
    const base = stabilizationData.current_state.current_price;
    const newP = Math.round(base * (1 + pct / 100));
    setSimPrice(String(newP));
  };

  if (loading && !stabilizationData) {
    return (
      <div className="card" style={{ textAlign: 'center', padding: '4rem 2rem' }}>
        <Activity size={28} className="spin" color="var(--accent-blue)" style={{ margin: '0 auto 1rem' }} />
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
          Reconstructing rolling transaction stream and computing control envelope...
        </p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="card" style={{ borderLeft: '3px solid var(--unstable-border)', padding: '2rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '0.75rem' }}>
          <AlertTriangle size={22} color="var(--unstable-text)" />
          <h3 style={{ color: 'var(--unstable-text)', fontSize: '1.1rem' }}>
            Stabilization Service Communication Error
          </h3>
        </div>
        <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '1.25rem' }}>
          {error}
        </p>
        <button
          className="btn btn-secondary"
          onClick={() => setSelectedProductId(selectedProductId)}
        >
          <RotateCcw size={14} />
          <span>Retry Connection</span>
        </button>
      </div>
    );
  }

  const currentState = stabilizationData?.current_state || {};
  const constraintRes = stabilizationData?.constraint_result || {};
  const selectedCandidate = stabilizationData?.selected_candidate || {};
  const snapshot = stabilizationData?.stream_snapshot || {};
  const freshness = stabilizationData?.freshness || {};
  const candidates = stabilizationData?.candidate_controls || [];

  const selectedForGauge = candidates.find((c) => c.is_selected) || candidates[1] || {};

  // Separate events into active window (age <= 60s) and historical
  const activeWindowEvents = eventsData.filter(
    (ev) => ev.is_in_active_window === true || (ev.event_age_seconds !== null && ev.event_age_seconds <= 60)
  );
  const historicalEvents = eventsData;

  const freshnessValueFormatted =
    freshness.freshness !== undefined && freshness.freshness !== null
      ? freshness.freshness.toFixed(3)
      : '0.000';
  const freshnessClassLabel = humanize(freshness.freshness_class || 'STALE');

  return (
    <>
      <div className="page-header">
        <div>
          <h1 className="page-title">Transaction Stabilization</h1>
        </div>
      </div>

      {/* 1. Target Product Selector & Advisory Banner */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <span style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-secondary)' }}>
            TARGET PRODUCT:
          </span>
          <div style={{ display: 'flex', gap: '0.5rem' }}>
            {productsList.map((p) => (
              <button
                key={p.id}
                className={`btn ${selectedProductId === p.id ? 'btn-primary' : 'btn-secondary'}`}
                style={{ padding: '0.4rem 0.85rem', fontSize: '0.8rem' }}
                onClick={() => setSelectedProductId(p.id)}
              >
                #{p.id} {p.name}
              </button>
            ))}
          </div>
        </div>

        <div className="badge caution" style={{ padding: '0.35rem 0.75rem' }}>
          <Info size={13} />
          <span>Advisory Only: Automatic database price execution is disabled.</span>
        </div>
      </div>

      {/* 2. Live Telemetry Strip - Humanized Terminology & Bugfix (Item 5 & 7) */}
      <div className="summary-grid">
        <div className="summary-card">
          <div className="summary-details">
            <span className="summary-label">Current Price</span>
            <span className="summary-value">
              ₹{currentState.current_price?.toLocaleString('en-IN')}
            </span>
            <span className="summary-subtext">PostgreSQL physical base</span>
          </div>
        </div>

        <div className="summary-card">
          <div className="summary-details">
            <span className="summary-label">Inventory & Demand</span>
            <span className="summary-value">
              {currentState.inventory}u / {currentState.demand_score?.toFixed(0)}
            </span>
            <span className="summary-subtext">
              Delay: {currentState.delivery_delay_minutes?.toFixed(1)} min
            </span>
          </div>
        </div>

        {/* Item 7: Transaction Freshness (No hard-coded lambda) */}
        <div className="summary-card">
          <div className="summary-details">
            <span className="summary-label">Transaction Freshness</span>
            <span
              className="summary-value"
              style={{
                color: freshness.freshness_class === 'FRESH' ? 'var(--safe-text)' : 'var(--caution-text)',
              }}
            >
              {freshnessValueFormatted}
            </span>
            <span className="summary-subtext">
              {freshnessClassLabel}
            </span>
          </div>
        </div>

        {/* Item 5: Control Authority */}
        <div className="summary-card">
          <div className="summary-details">
            <span className="summary-label">Control Authority</span>
            <span className="summary-value">
              {humanize(selectedCandidate.envelope_decision || 'HOLD')}
            </span>
            <span className="summary-subtext">
              {selectedCandidate.authority_percentage ?? 0}% Permitted Authority
            </span>
          </div>
        </div>
      </div>

      {/* 3. Visual Pipeline Stepper - Responsive without horizontal scrollbar (Item 4 & 6) */}
      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">Stabilization Pipeline Execution Flow</h3>
            
          </div>
        </div>

        <div className="pipeline-stepper" style={{ overflowX: 'visible', flexWrap: 'nowrap' }}>
          <div className="pipeline-chip">
            <span>Committed Transactions</span>
          </div>
          <span className="pipeline-chip-arrow">→</span>
          <div className="pipeline-chip">
            <span>Observed Trend</span>
          </div>
          <span className="pipeline-chip-arrow">→</span>
          <div className="pipeline-chip">
            <span>Stabilization Target</span>
          </div>
          <span className="pipeline-chip-arrow">→</span>
          <div className="pipeline-chip">
            <span>Conflict Analysis</span>
          </div>
          <span className="pipeline-chip-arrow">→</span>
          <div className="pipeline-chip">
            <span>Control Authority</span>
          </div>
        </div>
      </div>

      {/* 4. Dual-Angle Conflict Visualizer (Item 8) */}
      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">Dual-Angle Geometric Conflict</h3>
            
          </div>
        </div>

        <DualAngleVisualizer
          thetaState={selectedForGauge.theta_state}
          stateClass={selectedForGauge.state_conflict_class}
          thetaControl={selectedForGauge.theta_control}
          controlClass={selectedForGauge.control_conflict_class}
        />
      </div>

      {/* 5. Stabilization Need & Vector Telemetry - Humanized Labels (Item 5 & 15) */}
      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">Operational Vectors & Safety Boundaries</h3>
            
          </div>
          {constraintRes.violated_constraints?.length > 0 ? (
            <span className="badge caution">
              {constraintRes.violated_constraints.map((c) => humanize(c)).join(', ')} Exceeded
            </span>
          ) : (
            <span className="badge safe">All Boundaries Satisfied</span>
          )}
        </div>

        <div className="grid-3">
          <div style={{ background: '#f8fafc', padding: '1rem', borderRadius: 'var(--radius-inner)', border: '1px solid var(--border-subtle)' }}>
            <span style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', fontWeight: 600 }}>
              Observed Transaction Trend
            </span>
            <div className="font-mono font-bold" style={{ margin: '0.35rem 0', fontSize: '0.88rem' }}>
              [{snapshot.combined_gradient_vector?.map((v) => Number(v).toFixed(2)).join(', ') || '0.00, 0.00, 0.00, 0.00'}]
            </div>
            <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
              {snapshot.event_count || 0} events recorded in active window
            </span>
          </div>

          <div style={{ background: '#f8fafc', padding: '1rem', borderRadius: 'var(--radius-inner)', border: '1px solid var(--border-subtle)' }}>
            <span style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', fontWeight: 600 }}>
              Desired Stabilization Direction
            </span>
            <div className="font-mono font-bold" style={{ margin: '0.35rem 0', fontSize: '0.88rem' }}>
              [{constraintRes.desired_stabilization_vector?.map((v) => Number(v).toFixed(2)).join(', ') || '0.00, 0.00, 0.00, 0.00'}]
            </div>
            <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
              Target boundary restoration trajectory
            </span>
          </div>

          <div style={{ background: '#f8fafc', padding: '1rem', borderRadius: 'var(--radius-inner)', border: '1px solid var(--border-subtle)' }}>
            <span style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', fontWeight: 600 }}>
              Proposed Control Effect
            </span>
            <div className="font-mono font-bold" style={{ margin: '0.35rem 0', fontSize: '0.88rem' }}>
              [{selectedForGauge.operational_effect_vector?.map((v) => Number(v).toFixed(2)).join(', ') || '0.00, 0.00, 0.00, 0.00'}]
            </div>
            <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
              Candidate: {selectedForGauge.label}
            </span>
          </div>
        </div>
      </div>

      {/* 6. Candidate Controls Cards (Item 4, 15 & 16) */}
      <div>
        <div style={{ marginBottom: '0.75rem' }}>
          <h3 className="card-title">Candidate Control Evaluations</h3>
        
        </div>

        <div className="candidate-grid-clean">
          {candidates.map((cand) => (
            <ControlCandidateCard key={cand.label} candidate={cand} />
          ))}
        </div>
      </div>

      {/* 7. Prototype Control Simulator */}
      <div className="simulator-clean-card">
        <div className="card-header">
          <div>
            <h3 className="card-title">Prototype Control Simulator</h3>
          </div>
          <span className="badge neutral">Non-committing</span>
        </div>

        <form onSubmit={handleRunSimulation}>
          <div className="sim-input-row">
            <div>
              <span style={{ fontSize: '0.72rem', fontWeight: 600, color: 'var(--text-secondary)', display: 'block', marginBottom: '0.35rem' }}>
                PROPOSED PRICE (₹)
              </span>
              <input
                type="number"
                step="any"
                className="sim-input-clean"
                value={simPrice}
                onChange={(e) => setSimPrice(e.target.value)}
                placeholder="Enter candidate price"
              />
            </div>

            <div style={{ display: 'flex', flexDirection: 'column' }}>
              <span style={{ fontSize: '0.72rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '0.35rem' }}>
                QUICK DELTA:
              </span>
              <div style={{ display: 'flex', gap: '0.35rem' }}>
                <button type="button" className="btn btn-secondary" style={{ padding: '0.4rem 0.65rem', fontSize: '0.75rem' }} onClick={() => handleQuickDelta(-10)}>
                  -10%
                </button>
                <button type="button" className="btn btn-secondary" style={{ padding: '0.4rem 0.65rem', fontSize: '0.75rem' }} onClick={() => handleQuickDelta(-5)}>
                  -5%
                </button>
                <button type="button" className="btn btn-secondary" style={{ padding: '0.4rem 0.65rem', fontSize: '0.75rem' }} onClick={() => handleQuickDelta(0)}>
                  HOLD
                </button>
                <button type="button" className="btn btn-secondary" style={{ padding: '0.4rem 0.65rem', fontSize: '0.75rem' }} onClick={() => handleQuickDelta(5)}>
                  +5%
                </button>
                <button type="button" className="btn btn-secondary" style={{ padding: '0.4rem 0.65rem', fontSize: '0.75rem' }} onClick={() => handleQuickDelta(10)}>
                  +10%
                </button>
              </div>
            </div>

            <button
              type="submit"
              className="btn btn-primary"
              disabled={simLoading}
              style={{ marginTop: 'auto', padding: '0.65rem 1.25rem' }}
            >
              <Play size={14} />
              <span>{simLoading ? 'Simulating...' : 'Simulate Candidate Envelope'}</span>
            </button>
          </div>
        </form>

        {simError && (
          <div className="explanation-box unstable" style={{ marginTop: '1rem' }}>
            <AlertTriangle size={15} />
            <span>{simError}</span>
          </div>
        )}

        {simResult && (
          <div style={{ marginTop: '1.25rem', background: '#f8fafc', padding: '1.25rem', borderRadius: 'var(--radius-inner)', border: '1px solid var(--border-subtle)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem' }}>
              <span style={{ fontWeight: 600 }}>
                Simulation Result: Proposed ₹{simResult.proposed_price?.toLocaleString('en-IN')} ({simResult.price_change_percent > 0 ? `+${simResult.price_change_percent}%` : `${simResult.price_change_percent}%`})
              </span>
              <span
                className={`badge ${
                  simResult.envelope_decision === 'ALLOW'
                    ? 'safe'
                    : simResult.envelope_decision === 'LIMIT'
                    ? 'caution'
                    : 'unstable'
                }`}
              >
                {humanize(simResult.envelope_decision)} ({simResult.authority_percentage}% Authority)
              </span>
            </div>

            <div className="grid-3">
              <div>
                <span style={{ fontSize: '0.72rem', color: 'var(--text-secondary)' }}>Control Alignment:</span>
                <div style={{ fontWeight: 600 }}>{simResult.theta_control ? `${simResult.theta_control.toFixed(1)}°` : '0.0°'} • {humanize(simResult.control_conflict_class)}</div>
              </div>
              <div>
                <span style={{ fontSize: '0.72rem', color: 'var(--text-secondary)' }}>Envelope Score:</span>
                <div style={{ fontWeight: 600 }}>{simResult.envelope_score?.toFixed(3)}</div>
              </div>
              <div>
                <span style={{ fontSize: '0.72rem', color: 'var(--text-secondary)' }}>Permitted Price:</span>
                <div style={{ color: 'var(--accent-blue)', fontSize: '1.15rem', fontWeight: 700 }}>
                  ₹{simResult.permitted_price?.toLocaleString('en-IN')}
                </div>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* 8. Active 60s Window Card */}
      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">Active 60-Second Rolling Window</h3>
          </div>
          <span className="badge neutral">
            Window: 60s • {activeWindowEvents.length} Active Events
          </span>
        </div>

        <TransactionStreamTable
          events={activeWindowEvents}
          activeWindowSeconds={60}
        />
      </div>

      {/* 9. Technical Details Collapsible Section (Item 5, 7 & 17) */}
      <div className="collapsible-details">
        <button
          className="collapsible-trigger"
          onClick={() => setShowTechnicalDetails(!showTechnicalDetails)}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <HelpCircle size={15} color="var(--accent-blue)" />
            <span>Technical Details</span>
          </div>
          {showTechnicalDetails ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
        </button>

        {showTechnicalDetails && (
          <div className="collapsible-content">
            <div className="grid-2">
              <div style={{ background: '#f8fafc', padding: '1rem', borderRadius: 'var(--radius-inner)', border: '1px solid var(--border-subtle)' }}>
                <span className="font-mono font-bold text-xs" style={{ color: 'var(--accent-blue)' }}>
                  G_obs, G_des, G_ctrl & Dual Angles
                </span>
                <div className="font-mono text-xs" style={{ margin: '0.35rem 0', fontWeight: 600 }}>
                  θ_state = angle(G_obs, G_des)
                </div>
                <div className="font-mono text-xs" style={{ margin: '0.2rem 0 0.35rem', fontWeight: 600 }}>
                  θ_control = angle(G_des, G_ctrl)
                </div>
                <p style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                  G_obs represents observed transaction velocities across dimensions [price, demand, inventory, delay].
                  G_des is the restoration trajectory targeting constraint satisfaction.
                  G_ctrl is the proposed operational control impact vector.
                  D_s = 1.0 - (θ_state / 180°). A_c = 1.0 - (θ_control / 180°).
                </p>
              </div>

              <div style={{ background: '#f8fafc', padding: '1rem', borderRadius: 'var(--radius-inner)', border: '1px solid var(--border-subtle)' }}>
                <span className="font-mono font-bold text-xs" style={{ color: 'var(--safe-text)' }}>
                  Envelope Score (Se) & Freshness Decay
                </span>
                <div className="font-mono text-xs" style={{ margin: '0.35rem 0', fontWeight: 600 }}>
                  Se = 0.40·Ac + 0.25·Fc + 0.15·V + 0.20·Ds
                </div>
                <div className="font-mono text-xs" style={{ margin: '0.2rem 0 0.35rem', color: 'var(--text-secondary)' }}>
                  Decay rate λ = {freshness.decay_rate !== undefined ? freshness.decay_rate : 0.02} s⁻¹ (Half-life: ~34.7s)
                </div>
                <p style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                  Weights: Ac (40%), Fc (25%), Constraint Severity V (15%), State Drift Ds (20%).
                  Gating: Se ≥ 0.75 ⇒ ALLOW (100%), 0.50 ≤ Se &lt; 0.75 ⇒ LIMIT (50%), Se &lt; 0.50 ⇒ HOLD (0%).
                  Opposing or orthogonal control angles trigger safety lockouts.
                </p>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* 10. Historical Audit Log */}
      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">Committed Transaction History (Historical Audit Log)</h3>
            
          </div>
          <button
            className="btn btn-secondary"
            onClick={() => setShowHistoryTable(!showHistoryTable)}
            style={{ padding: '0.3rem 0.6rem', fontSize: '0.72rem' }}
          >
            {showHistoryTable ? 'Hide Table' : 'Show Table'}
          </button>
        </div>

        {showHistoryTable && (
          <TransactionStreamTable
            events={historicalEvents}
            activeWindowSeconds={60}
          />
        )}
      </div>
    </>
  );
}
