import React, { useEffect, useState } from 'react';
import { ArrowUpRight, ChevronDown, ChevronUp, HelpCircle } from 'lucide-react';
import StatusBadge from '../components/StatusBadge';
import DivergenceBadge from '../components/DivergenceBadge';

export default function AcapaAnalysisPage({ onSelectProduct }) {
  const [evaluations, setEvaluations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedProductId, setSelectedProductId] = useState(1);
  const [showTechnicalDetails, setShowTechnicalDetails] = useState(false);

  const humanize = (val) => {
    if (!val) return '';
    const map = {
      PARTIAL_CONFLICT: 'Partial Conflict',
      ALIGNED: 'Aligned',
      CONFLICT: 'Conflict',
      SAFE: 'Safe',
      CAUTION: 'Caution',
      UNSTABLE: 'Unstable',
    };
    return map[val] || val.replace(/_/g, ' ').toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase());
  };

  useEffect(() => {
    fetch('/api/acapa', { cache: 'no-store' })
      .then((res) => res.json())
      .then((data) => {
        setEvaluations(data);
        setLoading(false);
      })
      .catch((err) => {
        console.error('Error fetching ACAPA analysis:', err);
        setLoading(false);
      });
  }, []);

  const currentEval = evaluations.find((e) => e.product_id === selectedProductId) || evaluations[0] || {};

  return (
    <>
      <div className="page-header">
        <div>
          <h1 className="page-title">ACAPA Stability Analysis</h1>
        </div>
      </div>

      {/* Target Product Selector */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '0.5rem' }}>
        <span style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-secondary)' }}>
          TARGET PRODUCT:
        </span>
        <div style={{ display: 'flex', gap: '0.5rem' }}>
          {evaluations.map((e) => (
            <button
              key={e.product_id}
              className={`btn ${selectedProductId === e.product_id ? 'btn-primary' : 'btn-secondary'}`}
              style={{ padding: '0.4rem 0.85rem', fontSize: '0.8rem' }}
              onClick={() => setSelectedProductId(e.product_id)}
            >
              #{e.product_id} {e.product_name}
            </button>
          ))}
        </div>
      </div>

      {/* 4 Primary Metric Cards for Selected Product (Item 5 & 13) */}
      <div className="summary-grid">
        {/* Metric 1: Divergence Angle */}
        <div className="summary-card">
          <div className="summary-details">
            <span className="summary-label">State Divergence</span>
            <span className="summary-value">
              {currentEval.conflict_angle !== undefined ? `${Number(currentEval.conflict_angle).toFixed(1)}°` : '0.0°'}
            </span>
            <div style={{ marginTop: '0.35rem' }}>
              <DivergenceBadge level={currentEval.conflict_level} angle={currentEval.conflict_angle} />
            </div>
          </div>
        </div>

        {/* Metric 2: Divergence Reliability */}
        <div className="summary-card">
          <div className="summary-details">
            <span className="summary-label">Divergence Reliability</span>
            <span className="summary-value">
              {currentEval.conflict_reliability !== undefined ? currentEval.conflict_reliability : '1.000'}
            </span>
            <span className="summary-subtext">Weight: 50%</span>
          </div>
        </div>

        {/* Metric 3: Freshness */}
        <div className="summary-card">
          <div className="summary-details">
            <span className="summary-label">Prediction Freshness</span>
            <span className="summary-value">
              {currentEval.freshness !== undefined ? currentEval.freshness : '1.000'}
            </span>
            <span className="summary-subtext">Weight: 30%</span>
          </div>
        </div>

        {/* Metric 4: Decisiveness */}
        <div className="summary-card">
          <div className="summary-details">
            <span className="summary-label">Classifier Decisiveness</span>
            <span className="summary-value">
              {currentEval.prediction_certainty !== undefined ? currentEval.prediction_certainty : '1.000'}
            </span>
            <span className="summary-subtext">Weight: 20%</span>
          </div>
        </div>
      </div>

      {/* Stability Score Card Highlight */}
      <div className="card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: '#f8fafc' }}>
        <div>
          <span style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', fontWeight: 500 }}>
            COMPOSITE STABILITY EVALUATION
          </span>
          <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginTop: '0.25rem' }}>
            <span style={{ fontSize: '1.75rem', fontWeight: 700, color: 'var(--text-primary)' }}>
              {currentEval.stability_score}
            </span>
            <StatusBadge status={currentEval.stability_band} />
          </div>
        </div>
        <div style={{ textAlign: 'right' }}>
          <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Conflict Gate Status:</span>
          <div style={{ fontWeight: 600, color: currentEval.conflict_angle >= 45 ? 'var(--unstable-text)' : 'var(--safe-text)' }}>
            {currentEval.conflict_angle >= 45 ? 'Hard Gate Locked (Unstable)' : 'Passed Stability Gate'}
          </div>
        </div>
      </div>

      {/* Technical Details Collapsible Section (Item 17) */}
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
            <div className="grid-3">
              <div style={{ background: '#f8fafc', padding: '1rem', borderRadius: 'var(--radius-inner)', border: '1px solid var(--border-subtle)' }}>
                <span className="font-bold font-mono text-xs" style={{ color: 'var(--accent-blue)' }}>
                  1. Divergence Angle (θ)
                </span>
                <div className="font-mono text-xs" style={{ margin: '0.35rem 0', fontWeight: 600 }}>
                  θ = arccos((V_state • V_pred) / (||Vs|| ||Vp||))
                </div>
                <p style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                  Cosine angle between normalized physical state vector [d, i, δ] and AI forecast vector [^d, ^p, ^δ].
                </p>
              </div>

              <div style={{ background: '#f8fafc', padding: '1rem', borderRadius: 'var(--radius-inner)', border: '1px solid var(--border-subtle)' }}>
                <span className="font-bold font-mono text-xs" style={{ color: 'var(--accent-blue)' }}>
                  2. Reliability Score (C)
                </span>
                <div className="font-mono text-xs" style={{ margin: '0.35rem 0', fontWeight: 600 }}>
                  C = 1.0 - (θ / 90.0°)
                </div>
                <p style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                  Reliability metric normalized strictly to [0.0, 1.0]. Angle 0° evaluates to 1.0; 45° evaluates to 0.5.
                </p>
              </div>

              <div style={{ background: '#f8fafc', padding: '1rem', borderRadius: 'var(--radius-inner)', border: '1px solid var(--border-subtle)' }}>
                <span className="font-bold font-mono text-xs" style={{ color: 'var(--accent-blue)' }}>
                  3. Temporal Decay (F)
                </span>
                <div className="font-mono text-xs" style={{ margin: '0.35rem 0', fontWeight: 600 }}>
                  F = exp(-λ • Δt), λ = 0.02
                </div>
                <p style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                  Confidence exponential decay with respect to elapsed time since forecast generation. Fresh evaluations evaluate to 1.0.
                </p>
              </div>

              <div style={{ background: '#f8fafc', padding: '1rem', borderRadius: 'var(--radius-inner)', border: '1px solid var(--border-subtle)' }}>
                <span className="font-bold font-mono text-xs" style={{ color: 'var(--accent-blue)' }}>
                  4. Decisiveness (U)
                </span>
                <div className="font-mono text-xs" style={{ margin: '0.35rem 0', fontWeight: 600 }}>
                  U = |2p - 1|, p = P(stockout)
                </div>
                <p style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                  Measures model certainty distance from maximum entropy (p = 0.5). At p = 0 or 1, U = 1.0.
                </p>
              </div>

              <div style={{ background: '#f8fafc', padding: '1rem', borderRadius: 'var(--radius-inner)', border: '1px solid var(--border-subtle)' }}>
                <span className="font-bold font-mono text-xs" style={{ color: 'var(--safe-text)' }}>
                  5. Composite Stability (S)
                </span>
                <div className="font-mono text-xs" style={{ margin: '0.35rem 0', fontWeight: 600 }}>
                  S = 0.50C + 0.30F + 0.20U
                </div>
                <p style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                  Weighted linear combination: Directional consistency (50%), prediction recency (30%), decisiveness (20%).
                </p>
              </div>

              <div style={{ background: '#f8fafc', padding: '1rem', borderRadius: 'var(--radius-inner)', border: '1px solid var(--border-subtle)' }}>
                <span className="font-bold font-mono text-xs" style={{ color: 'var(--unstable-text)' }}>
                  6. Gating Logic
                </span>
                <div className="font-mono text-xs" style={{ margin: '0.35rem 0', fontWeight: 600 }}>
                  θ ≥ 45° ⇒ UNSTABLE (Hard Lock)
                </div>
                <p style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                  If θ ≥ 45°, UNSTABLE is enforced regardless of S. If 20° ≤ θ &lt; 45°, capped at CAUTION.
                </p>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Component-Wise Algorithmic Verification Table */}
      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">Catalog Stability Verification</h3>
          </div>
        </div>

        <div className="table-wrap">
          <table className="clean-table">
            <thead>
              <tr>
                <th>Product</th>
                <th>Divergence Angle</th>
                <th>Conflict Level</th>
                <th>Reliability</th>
                <th>Freshness</th>
                <th>Decisiveness</th>
                <th>Stability Score</th>
                <th>Band</th>
                <th>Gate Status</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {evaluations.map((e) => (
                <tr
                  key={e.product_id}
                  style={{ cursor: 'pointer' }}
                  onClick={() => onSelectProduct(e.product_id)}
                >
                  <td style={{ fontWeight: 600, color: 'var(--text-primary)' }}>
                    {e.product_name}
                  </td>
                  <td style={{ fontWeight: 600 }}>
                    {Number(e.conflict_angle).toFixed(1)}°
                  </td>
                  <td>
                    <DivergenceBadge level={e.conflict_level} angle={e.conflict_angle} />
                  </td>
                  <td>{e.conflict_reliability}</td>
                  <td>{e.freshness}</td>
                  <td>{e.prediction_certainty}</td>
                  <td
                    style={{
                      fontWeight: 600,
                      color:
                        e.stability_band === 'SAFE'
                          ? 'var(--safe-text)'
                          : e.stability_band === 'CAUTION'
                          ? 'var(--caution-text)'
                          : 'var(--unstable-text)',
                    }}
                  >
                    {e.stability_score}
                  </td>
                  <td>
                    <StatusBadge status={e.stability_band} />
                  </td>
                  <td
                    style={{
                      fontWeight: 600,
                      fontSize: '0.78rem',
                      color: e.conflict_angle >= 45 ? 'var(--unstable-text)' : 'var(--safe-text)',
                    }}
                  >
                    {e.conflict_angle >= 45 ? 'Hard Lock' : 'Passed'}
                  </td>
                  <td>
                    <button
                      className="btn btn-secondary"
                      style={{ padding: '0.25rem 0.55rem', fontSize: '0.72rem' }}
                    >
                      Inspect <ArrowUpRight size={11} />
                    </button>
                  </td>
                </tr>
              ))}
              {evaluations.length === 0 && (
                <tr>
                  <td
                    colSpan="10"
                    style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-muted)' }}
                  >
                    {loading ? 'Executing ACAPA stability evaluations...' : 'No evaluations found.'}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
