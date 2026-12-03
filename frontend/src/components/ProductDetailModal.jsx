import React from 'react';
import { X, Info, ChevronDown } from 'lucide-react';
import StatusBadge from './StatusBadge';
import VectorVisualizer from './VectorVisualizer';

export default function ProductDetailModal({ product, onClose }) {
  if (!product) return null;

  const humanize = (val) => {
    if (!val) return '';
    const map = {
      'HUMAN REVIEW REQUIRED': 'Human Review Required',
      'SAFE (OPTIMAL)': 'Safe (Optimal)',
      'RE-EVALUATE / HOLD AUTOMATIC PRICE CHANGE': 'Re-evaluate / Hold Price Change',
      SAFE: 'Safe',
      CAUTION: 'Caution',
      UNSTABLE: 'Unstable',
      HOLD: 'Hold',
      DECREASE: 'Decrease',
      INCREASE: 'Increase',
    };
    return map[val] || val.replace(/_/g, ' ').toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase());
  };

  const pricing = product.pricing_recommendation || {};
  const currentPriceFormatted = `₹${Number(product.current_price || 0).toLocaleString('en-IN')}`;
  const recPriceFormatted = pricing.recommended_price
    ? `₹${Number(pricing.recommended_price).toLocaleString('en-IN')}`
    : currentPriceFormatted;

  const statusBandLower = (product.stability_band || 'unstable').toLowerCase();
  const priceChangeText = pricing.percentage_change !== undefined
    ? (pricing.percentage_change > 0 ? `+${pricing.percentage_change}%` : `${pricing.percentage_change}%`)
    : '0%';

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()}>
        {/* Header */}
        <div className="modal-header">
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
              <h2 style={{ fontSize: '1.65rem', fontWeight: 700, color: 'var(--text-primary)', lineHeight: 1.2 }}>
                {product.product_name}
              </h2>
              <span style={{ fontSize: '0.8125rem', color: 'var(--text-muted)' }}>
                [ID #{product.product_id}]
              </span>
              <StatusBadge status={product.stability_band} />
            </div>
            <span style={{ fontSize: '0.8125rem', color: 'var(--text-secondary)', marginTop: '0.2rem', display: 'block' }}>
              Inference Time: {product.predicted_at ? new Date(product.predicted_at).toLocaleString() : 'Live'}
            </span>
          </div>
          <button className="btn btn-secondary" style={{ padding: '0.4rem 0.6rem' }} onClick={onClose} title="Close modal">
            <X size={16} />
          </button>
        </div>

        {/* Modal Body */}
        <div className="modal-body">
          {/* Item 4: Continuous Processing Pipeline (Same neutral appearance, no fake active tab) */}
          <div className="pipeline-stepper" style={{ overflowX: 'hidden', flexWrap: 'nowrap', width: '100%', justifyContent: 'space-between' }}>
            <div className="pipeline-chip">
              <span>01 Physical State</span>
            </div>
            <span className="pipeline-chip-arrow" style={{ color: 'var(--accent-blue)', opacity: 0.6 }}>→</span>
            <div className="pipeline-chip">
              <span>02 AI Prediction</span>
            </div>
            <span className="pipeline-chip-arrow" style={{ color: 'var(--accent-blue)', opacity: 0.6 }}>→</span>
            <div className="pipeline-chip">
              <span>03 Divergence</span>
            </div>
            <span className="pipeline-chip-arrow" style={{ color: 'var(--accent-blue)', opacity: 0.6 }}>→</span>
            <div className="pipeline-chip">
              <span>04 Prediction Freshness</span>
            </div>
            <span className="pipeline-chip-arrow" style={{ color: 'var(--accent-blue)', opacity: 0.6 }}>→</span>
            <div className="pipeline-chip">
              <span>05 Stability</span>
            </div>
          </div>

          {/* Section: Physical State vs AI Forecast (Item 6: No numbering) */}
          <div className="grid-2">
            {/* Physical State */}
            <div className="info-box">
              <h4 style={{ fontSize: '1.05rem', fontWeight: 600 }}>Physical State</h4>
              <div className="info-row">
                <span className="label" style={{ fontSize: '0.875rem' }}>Current Price</span>
                <span className="val" style={{ fontSize: '0.95rem', fontWeight: 600 }}>{currentPriceFormatted}</span>
              </div>
              <div className="info-row">
                <span className="label" style={{ fontSize: '0.875rem' }}>Stock Inventory</span>
                <span className="val" style={{ fontSize: '0.95rem', fontWeight: 600 }}>{product.inventory} units</span>
              </div>
              <div className="info-row">
                <span className="label" style={{ fontSize: '0.875rem' }}>Demand Score</span>
                <span className="val" style={{ fontSize: '0.95rem', fontWeight: 600 }}>{product.demand_score} / 100</span>
              </div>
              <div className="info-row">
                <span className="label" style={{ fontSize: '0.875rem' }}>Fulfillment Delay</span>
                <span className="val" style={{ fontSize: '0.95rem', fontWeight: 600 }}>{product.delivery_delay_minutes} min</span>
              </div>
              <div className="info-row">
                <span className="label" style={{ fontSize: '0.875rem' }}>Confirmed Sales (1h)</span>
                <span className="val" style={{ fontSize: '0.95rem', fontWeight: 600 }}>{product.sales_quantity}</span>
              </div>
            </div>

            {/* AI Forecast */}
            <div className="info-box">
              <h4 style={{ fontSize: '1.05rem', fontWeight: 600 }}>AI Forecast</h4>
              <div className="info-row">
                <span className="label" style={{ fontSize: '0.875rem' }}>Predicted Future Demand</span>
                <span className="val" style={{ fontSize: '0.95rem', fontWeight: 600, color: 'var(--accent-blue)' }}>
                  {product.predicted_future_demand}
                </span>
              </div>
              <div className="info-row">
                <span className="label" style={{ fontSize: '0.875rem' }}>Stockout Probability</span>
                <span
                  className="val"
                  style={{
                    fontSize: '0.95rem',
                    fontWeight: 600,
                    color: product.stockout_probability > 0.3 ? 'var(--unstable-text)' : 'var(--safe-text)',
                  }}
                >
                  {(product.stockout_probability * 100).toFixed(2)}%
                </span>
              </div>
              <div className="info-row">
                <span className="label" style={{ fontSize: '0.875rem' }}>Stockout Risk Gate (≥ 40%)</span>
                <span className="val" style={{ fontSize: '0.95rem', fontWeight: 600 }}>
                  {product.stockout_risk ? 'High Risk' : 'Clear'}
                </span>
              </div>
              <div className="info-row">
                <span className="label" style={{ fontSize: '0.875rem' }}>Predicted Delivery Delay</span>
                <span className="val" style={{ fontSize: '0.95rem', fontWeight: 600 }}>{product.predicted_delivery_delay} min</span>
              </div>
              <div className="info-row">
                <span className="label" style={{ fontSize: '0.875rem' }}>Classifier Decisiveness</span>
                <span className="val" style={{ fontSize: '0.95rem', fontWeight: 600 }}>{product.prediction_certainty}</span>
              </div>
            </div>
          </div>

          {/* Section: State–Prediction Divergence (Item 6: Clean heading) */}
          <div className="info-box">
            <h4 style={{ fontSize: '1.05rem', fontWeight: 600 }}>State–Prediction Divergence</h4>
            <VectorVisualizer
              stateVector={product.state_vector}
              predictionVector={product.prediction_vector}
              conflictAngle={product.conflict_angle}
              conflictLevel={product.conflict_level}
            />
          </div>

          {/* Section: Stability Evaluation (Items 5 & 6: Clean title, NO visible formulas/lambda/weights) */}
          <div className="info-box">
            <h4 style={{ fontSize: '1.05rem', fontWeight: 600 }}>Stability Evaluation</h4>
            <div className="grid-3" style={{ marginTop: '0.5rem' }}>
              {/* Divergence Reliability */}
              <div style={{ background: '#f8fafc', padding: '1rem', borderRadius: 'var(--radius-inner)', border: '1px solid var(--border-subtle)' }}>
                <div style={{ fontSize: '0.875rem', color: 'var(--text-secondary)', fontWeight: 500 }}>
                  Divergence Reliability
                </div>
                <div style={{ fontSize: '1.45rem', fontWeight: 700, margin: '0.35rem 0 0', color: 'var(--text-primary)' }}>
                  {product.conflict_reliability}
                </div>
              </div>

              {/* Prediction Freshness */}
              <div style={{ background: '#f8fafc', padding: '1rem', borderRadius: 'var(--radius-inner)', border: '1px solid var(--border-subtle)' }}>
                <div style={{ fontSize: '0.875rem', color: 'var(--text-secondary)', fontWeight: 500 }}>
                  Prediction Freshness
                </div>
                <div style={{ fontSize: '1.45rem', fontWeight: 700, margin: '0.35rem 0 0', color: 'var(--text-primary)' }}>
                  {product.freshness}
                </div>
              </div>

              {/* Stability Score */}
              <div style={{ background: '#f8fafc', padding: '1rem', borderRadius: 'var(--radius-inner)', border: '1px solid var(--border-subtle)' }}>
                <div style={{ fontSize: '0.875rem', color: 'var(--text-secondary)', fontWeight: 500 }}>
                  Stability Score
                </div>
                <div style={{ display: 'flex', alignItems: 'baseline', gap: '0.5rem', marginTop: '0.35rem' }}>
                  <span
                    style={{
                      fontSize: '1.45rem',
                      fontWeight: 700,
                      color:
                        product.stability_band === 'SAFE'
                          ? 'var(--safe-text)'
                          : product.stability_band === 'CAUTION'
                          ? 'var(--caution-text)'
                          : 'var(--unstable-text)',
                    }}
                  >
                    {product.stability_score}
                  </span>
                  <span style={{ fontSize: '0.82rem', fontWeight: 600, color: product.stability_band === 'SAFE' ? 'var(--safe-text)' : product.stability_band === 'CAUTION' ? 'var(--caution-text)' : 'var(--unstable-text)' }}>
                    {humanize(product.stability_band)}
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* Section: Pricing Policy (Items 7 & 8: Three equal metric columns, normal font, advisory banner below) */}
          <div className="info-box" style={{ borderLeft: '3px solid var(--accent-blue)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem' }}>
              <h4 style={{ fontSize: '1.05rem', fontWeight: 600 }}>Pricing Policy</h4>
              <span className="badge neutral">Advisory Policy</span>
            </div>

            {/* Three Equal Metric Columns */}
            <div
              style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(3, 1fr)',
                gap: '1rem',
                margin: '0.5rem 0 1rem',
              }}
            >
              <div style={{ background: '#f8fafc', padding: '0.85rem 1rem', borderRadius: 'var(--radius-inner)', border: '1px solid var(--border-subtle)' }}>
                <span className="label" style={{ fontSize: '0.8125rem', color: 'var(--text-secondary)', display: 'block', marginBottom: '0.35rem' }}>
                  Directive
                </span>
                <span className="val" style={{ fontSize: '1.25rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                  {humanize(pricing.action || 'HOLD').toUpperCase()}
                </span>
              </div>

              <div style={{ background: '#f8fafc', padding: '0.85rem 1rem', borderRadius: 'var(--radius-inner)', border: '1px solid var(--border-subtle)' }}>
                <span className="label" style={{ fontSize: '0.8125rem', color: 'var(--text-secondary)', display: 'block', marginBottom: '0.35rem' }}>
                  Recommended Price
                </span>
                <span className="val" style={{ fontSize: '1.25rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                  {recPriceFormatted}
                </span>
              </div>

              <div style={{ background: '#f8fafc', padding: '0.85rem 1rem', borderRadius: 'var(--radius-inner)', border: '1px solid var(--border-subtle)' }}>
                <span className="label" style={{ fontSize: '0.8125rem', color: 'var(--text-secondary)', display: 'block', marginBottom: '0.35rem' }}>
                  Price Change
                </span>
                <span className="val" style={{ fontSize: '1.25rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                  {priceChangeText}
                </span>
              </div>
            </div>

            {/* Advisory Policy Explanation */}
            <div style={{ padding: '0.85rem 1rem', background: '#f8fafc', borderRadius: 'var(--radius-inner)', border: '1px solid var(--border-subtle)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem', marginBottom: '0.3rem' }}>
                <strong style={{ fontSize: '0.875rem', color: 'var(--text-primary)' }}>
                  {humanize(pricing.status_flag) || 'Human Review Required'}
                </strong>
              </div>
              <p style={{ fontSize: '0.8125rem', color: 'var(--text-secondary)', lineHeight: 1.5, margin: 0 }}>
                {pricing.reason || 'Partial state–prediction divergence or borderline stability was detected. Manual review is required before applying a pricing change.'}
              </p>
            </div>
          </div>

          {/* Section: Why this decision? */}
          <div className={`explanation-box ${statusBandLower}`}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem', marginBottom: '0.35rem', fontWeight: 600, fontSize: '0.875rem' }}>
              <Info size={15} /> Why this decision?
            </div>
            <div style={{ fontSize: '0.8125rem', lineHeight: 1.55 }}>{product.explanation}</div>
          </div>

          {/* Interpretation Note */}
          <div className="academic-notice">
            <Info size={16} style={{ flexShrink: 0, marginTop: '2px', color: 'var(--accent-blue)' }} />
            <div style={{ fontSize: '0.8125rem', lineHeight: 1.5 }}>
              <strong>Interpretation Note:</strong> A <code>Safe</code> classification indicates mathematical consistency between the physical state vector and the prediction vector. It does not imply benign business conditions (e.g., zero inventory correctly predicted with high stockout probability will evaluate as Safe due to vector alignment).
            </div>
          </div>

          {/* Item 15: Collapsed Technical Details Drawer */}
          <details className="tech-details-drawer" style={{ marginTop: '0.75rem' }}>
            <summary style={{ cursor: 'pointer', padding: '0.75rem 1rem', fontWeight: 600, fontSize: '0.875rem', color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', gap: '0.5rem', background: '#f8fafc', borderRadius: 'var(--radius-inner)', border: '1px solid var(--border-subtle)' }}>
              <span>Technical Details</span>
              <ChevronDown size={14} className="details-chevron" />
            </summary>
            <div style={{ padding: '1rem', background: '#ffffff', border: '1px solid var(--border-subtle)', borderTop: 'none', borderRadius: '0 0 var(--radius-inner) var(--radius-inner)' }}>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '1rem', marginBottom: '1rem' }}>
                <div>
                  <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', fontWeight: 600, marginBottom: '0.35rem' }}>
                    Mathematical Formulation
                  </div>
                  <div className="font-mono" style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', lineHeight: 1.8 }}>
                    <div>C = 1 - (θ / 90°) [Weight: 0.50]</div>
                    <div>F = exp(-λt) [Weight: 0.30, λ=0.02 s⁻¹]</div>
                    <div>U = Certainty [Weight: 0.20]</div>
                    <div>S = 0.50·C + 0.30·F + 0.20·U</div>
                  </div>
                </div>
                <div>
                  <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', fontWeight: 600, marginBottom: '0.35rem' }}>
                    Safety Gate Thresholds
                  </div>
                  <div className="font-mono" style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', lineHeight: 1.8 }}>
                    <div>θ Hard Limit: 45.0° (Lock to Unstable)</div>
                    <div>Stockout Risk Gate: P(stockout) ≥ 0.40</div>
                    <div>Safe Band: S ≥ 0.70 & θ &lt; 45°</div>
                    <div>Caution Band: 0.40 ≤ S &lt; 0.70</div>
                  </div>
                </div>
              </div>

              <div style={{ borderTop: '1px solid var(--border-subtle)', paddingTop: '0.75rem' }}>
                <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', fontWeight: 600, marginBottom: '0.35rem' }}>
                  Raw System Vectors
                </div>
                <div className="font-mono" style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', lineHeight: 1.8 }}>
                  <div>State Vector (v_state): [{product.state_vector?.map((v) => Number(v).toFixed(4)).join(', ') || 'N/A'}]</div>
                  <div>Prediction Vector (v_pred): [{product.prediction_vector?.map((v) => Number(v).toFixed(4)).join(', ') || 'N/A'}]</div>
                  <div>Conflict Angle (θ): {product.conflict_angle !== undefined ? `${Number(product.conflict_angle).toFixed(2)}°` : 'N/A'}</div>
                </div>
              </div>
            </div>
          </details>
        </div>

        {/* Footer */}
        <div className="modal-footer">
          <button className="btn btn-secondary" onClick={onClose}>
            Close Inspection
          </button>
        </div>
      </div>
    </div>
  );
}
