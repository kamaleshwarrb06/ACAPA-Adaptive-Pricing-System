import React from 'react';
import { CheckCircle, AlertTriangle, ShieldX, Sparkles } from 'lucide-react';

/**
 * ControlCandidateCard Component
 * Displays candidate control evaluation (-5%, HOLD, +5%)
 * with human-readable labels, clean typography, and consistent terminology.
 */
export default function ControlCandidateCard({ candidate }) {
  const {
    label,
    proposed_price,
    price_change_percent,
    theta_control,
    control_conflict_class,
    envelope_score,
    hard_gate,
    envelope_decision,
    authority_percentage,
    permitted_price,
    is_selected,
  } = candidate;

  const humanize = (val) => {
    if (!val) return '';
    const map = {
      ALLOW: 'Allow',
      LIMIT: 'Limit',
      HOLD: 'Hold',
      NONE: 'Pass',
      PASS: 'Pass',
      OPPOSING_CONTROL_GATE: 'Opposing Control Locked',
      ORTHOGONAL_CONTROL_GATE: 'Orthogonal Control Locked',
      ALIGNED: 'Aligned',
      PARTIAL_DIVERGENCE: 'Partial Divergence',
      ORTHOGONAL_CONFLICT: 'Orthogonal Conflict',
      OPPOSING_CONTROL: 'Opposing Control',
      NO_CONTROL_DIRECTION: 'No Control Direction',
    };
    return map[val] || val.replace(/_/g, ' ').toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase());
  };

  const getDecisionBadge = (decision) => {
    switch (decision) {
      case 'ALLOW':
        return (
          <span className="badge safe">
            <CheckCircle size={12} />
            <span>Allow (100% Authority)</span>
          </span>
        );
      case 'LIMIT':
        return (
          <span className="badge caution">
            <AlertTriangle size={12} />
            <span>Limit (50% Authority)</span>
          </span>
        );
      case 'HOLD':
      default:
        return (
          <span className="badge unstable">
            <ShieldX size={12} />
            <span>Hold (0% Authority)</span>
          </span>
        );
    }
  };

  const getAlignmentDisplay = (theta, cls, score) => {
    const humanCls = humanize(cls);
    if (theta === null || theta === undefined) {
      return <span>0.0° • {humanCls || 'Hold'}</span>;
    }
    const color =
      cls === 'ALIGNED'
        ? 'var(--safe-text)'
        : cls === 'PARTIAL_DIVERGENCE'
        ? 'var(--caution-text)'
        : 'var(--unstable-text)';
    return (
      <span style={{ color: color, fontWeight: 600 }}>
        {theta.toFixed(1)}° • {humanCls}
      </span>
    );
  };

  const isGateBlocked =
    hard_gate === 'OPPOSING_CONTROL_GATE' || hard_gate === 'ORTHOGONAL_CONTROL_GATE';

  return (
    <div className={`cand-card ${is_selected ? 'selected' : ''}`}>
      {is_selected && (
        <div className="selected-badge-clean">
          <Sparkles size={11} />
          <span>Selected Candidate</span>
        </div>
      )}

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', marginBottom: '0.25rem' }}>
        <h4 className="cand-title-clean">{label}</h4>
        <span
          style={{
            fontSize: '0.85rem',
            fontWeight: 600,
            color: price_change_percent > 0 ? 'var(--accent-blue)' : price_change_percent < 0 ? 'var(--safe-text)' : 'var(--text-secondary)',
          }}
        >
          {price_change_percent > 0 ? `+${price_change_percent}%` : `${price_change_percent}%`}
        </span>
      </div>

      <div className="cand-price-clean">
        ₹{proposed_price?.toLocaleString('en-IN')}
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '0.55rem', borderTop: '1px solid var(--border-subtle)', paddingTop: '0.75rem', marginBottom: '1rem' }}>
        {/* Control Alignment */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '0.82rem' }}>
          <span style={{ color: 'var(--text-secondary)' }}>Control Alignment</span>
          <span style={{ fontSize: '0.82rem' }}>
            {getAlignmentDisplay(theta_control, control_conflict_class, candidate.control_alignment)}
          </span>
        </div>

        {/* Envelope Score */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '0.82rem' }}>
          <span style={{ color: 'var(--text-secondary)' }}>Envelope Score</span>
          <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>
            {envelope_score !== undefined ? envelope_score.toFixed(3) : 'N/A'}
          </span>
        </div>

        {/* Gate Status */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '0.82rem' }}>
          <span style={{ color: 'var(--text-secondary)' }}>Gate Status</span>
          <span
            style={{
              fontWeight: 600,
              fontSize: '0.78rem',
              color: isGateBlocked ? 'var(--unstable-text)' : 'var(--safe-text)',
            }}
          >
            {humanize(hard_gate || 'Pass')}
          </span>
        </div>
      </div>

      {/* Authority & Permitted Price Card Box */}
      <div style={{ background: '#f8fafc', padding: '0.85rem', borderRadius: 'var(--radius-inner)', border: '1px solid var(--border-subtle)', marginTop: 'auto' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
          <span style={{ fontSize: '0.72rem', fontWeight: 600, color: 'var(--text-secondary)', textTransform: 'uppercase' }}>
            Authority
          </span>
          {getDecisionBadge(envelope_decision)}
        </div>

        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline' }}>
          <span style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>Permitted Price:</span>
          <span style={{ fontSize: '1.15rem', fontWeight: 700, color: 'var(--text-primary)' }}>
            ₹{permitted_price?.toLocaleString('en-IN')}
          </span>
        </div>
      </div>
    </div>
  );
}
