import React from 'react';

/**
 * DualAngleVisualizer Component
 * Apple-grade clean dual-angle gauges for:
 * 1. State Divergence
 * 2. Control Alignment
 *
 * Items 9 & 10:
 * - Descriptive status sits cleanly BELOW the semicircle and angle (14px separation).
 * - Empty state displays em-dash (—) instead of misleading 0.0° when no movement/control direction exists.
 * - Legend displays: "0° Aligned    90° Orthogonal    180° Opposing"
 */
export default function DualAngleVisualizer({
  thetaState,
  stateClass,
  thetaControl,
  controlClass,
}) {
  const humanize = (val) => {
    if (!val) return '';
    const map = {
      NO_OBSERVED_MOVEMENT: 'No Recent Movement',
      NO_CONTROL_DIRECTION: 'No Control Direction',
      PARTIAL_DIVERGENCE: 'Partial Divergence',
      PARTIAL_CONFLICT: 'Partial Conflict',
      ORTHOGONAL_CONFLICT: 'Orthogonal Conflict',
      OPPOSING_CONTROL: 'Opposing Control',
      STRONG_STATE_CONFLICT: 'Strong State Conflict',
      STABILIZING: 'Stabilizing',
      ALIGNED: 'Aligned Control',
      HOLD: 'No Control Direction',
    };
    return map[val] || val.replace(/_/g, ' ').toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase());
  };

  const renderGauge = (angle, label, classification, color, isZeroVector, emptyMessage) => {
    const size = 180;
    const center = size / 2;
    const radius = 64;
    const strokeWidth = 9;

    // Check whether this gauge has a valid active vector or is in empty state
    const isEmpty =
      isZeroVector ||
      angle === null ||
      angle === undefined ||
      isNaN(angle) ||
      classification === 'NO_OBSERVED_MOVEMENT' ||
      classification === 'NO_CONTROL_DIRECTION';

    const validAngle = !isEmpty && typeof angle === 'number';
    const displayAngle = validAngle ? Math.min(180, Math.max(0, angle)) : 0;

    const normalizedProgress = displayAngle / 180.0;
    const circumference = Math.PI * radius;
    const strokeDashoffset = circumference * (1 - normalizedProgress);

    const humanClass = humanize(classification);
    const statusText = isEmpty ? emptyMessage : humanClass;

    return (
      <div className="gauge-card">
        {/* Gauge Header */}
        <div style={{ width: '100%', marginBottom: '0.5rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span className="gauge-header-text" style={{ fontSize: '0.95rem', fontWeight: 600, color: 'var(--text-primary)' }}>
              {label}
            </span>
            <span
              className="badge"
              style={{
                background: isEmpty
                  ? '#f1f5f9'
                  : color === 'var(--safe-text)'
                  ? 'var(--safe-bg)'
                  : color === 'var(--caution-text)'
                  ? 'var(--caution-bg)'
                  : 'var(--unstable-bg)',
                color: isEmpty ? 'var(--text-secondary)' : color,
                border: `1px solid ${
                  isEmpty
                    ? '#cbd5e1'
                    : color === 'var(--safe-text)'
                    ? 'var(--safe-border)'
                    : color === 'var(--caution-text)'
                    ? 'var(--caution-border)'
                    : 'var(--unstable-border)'
                }`,
                fontSize: '0.72rem',
                fontWeight: 600,
              }}
            >
              {statusText}
            </span>
          </div>
        </div>

        {/* Semicircle SVG Arc & Angle Display */}
        <div
          style={{
            position: 'relative',
            width: size,
            height: size / 1.85,
            margin: '0.5rem auto 0',
            display: 'flex',
            justifyContent: 'center',
          }}
        >
          <svg width={size} height={size / 1.85} viewBox={`0 0 ${size} ${size / 1.85}`}>
            {/* Background Track Arc */}
            <path
              d={`M 22 ${center - 5} A ${radius} ${radius} 0 0 1 ${size - 22} ${center - 5}`}
              fill="none"
              stroke="var(--border-subtle)"
              strokeWidth={strokeWidth}
              strokeLinecap="round"
            />
            {/* Active Measured Arc (only when genuine vector exists) */}
            {validAngle && (
              <path
                d={`M 22 ${center - 5} A ${radius} ${radius} 0 0 1 ${size - 22} ${center - 5}`}
                fill="none"
                stroke={color}
                strokeWidth={strokeWidth}
                strokeDasharray={circumference}
                strokeDashoffset={strokeDashoffset}
                strokeLinecap="round"
                style={{ transition: 'stroke-dashoffset 0.6s ease' }}
              />
            )}
          </svg>

          {/* Value Display at Semicircle Base (ONLY angle or em-dash, no overlapping text) */}
          <div
            style={{
              position: 'absolute',
              bottom: '6px',
              left: 0,
              right: 0,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            {validAngle ? (
              <span style={{ fontSize: '1.55rem', fontWeight: 700, color: 'var(--text-primary)', lineHeight: 1 }}>
                {displayAngle.toFixed(1)}°
              </span>
            ) : (
              <span style={{ fontSize: '1.85rem', fontWeight: 700, color: 'var(--text-muted)', lineHeight: 1 }} title="No active movement detected">
                —
              </span>
            )}
          </div>
        </div>

        {/* Item 9: Descriptive Status cleanly placed BELOW semicircle with 14px vertical separation */}
        <div
          style={{
            marginTop: '14px',
            textAlign: 'center',
            minHeight: '1.25rem',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <span
            style={{
              fontSize: '0.85rem',
              fontWeight: 600,
              color: isEmpty ? 'var(--text-secondary)' : color,
            }}
          >
            {statusText}
          </span>
        </div>

        {/* Scale Ticks & Legend */}
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            width: '100%',
            fontSize: '0.72rem',
            color: 'var(--text-muted)',
            marginTop: '0.75rem',
            paddingTop: '0.65rem',
            borderTop: '1px solid var(--border-subtle)',
          }}
        >
          <span>0° Aligned</span>
          <span>90° Orthogonal</span>
          <span>180° Opposing</span>
        </div>
      </div>
    );
  };

  const getStateColor = (cls) => {
    if (!cls || cls === 'NO_OBSERVED_MOVEMENT') return 'var(--text-muted)';
    if (cls.includes('STABILIZING') || cls.includes('ALIGNED')) return 'var(--safe-text)';
    if (cls.includes('PARTIAL')) return 'var(--caution-text)';
    return 'var(--unstable-text)';
  };

  const getControlColor = (cls) => {
    if (!cls || cls === 'NO_CONTROL_DIRECTION') return 'var(--text-muted)';
    if (cls === 'ALIGNED') return 'var(--safe-text)';
    if (cls === 'PARTIAL_DIVERGENCE') return 'var(--caution-text)';
    return 'var(--unstable-text)';
  };

  return (
    <div className="gauges-row">
      {renderGauge(
        thetaState,
        'State Divergence',
        stateClass,
        getStateColor(stateClass),
        thetaState === null || stateClass === 'NO_OBSERVED_MOVEMENT',
        'No Recent Movement'
      )}

      {renderGauge(
        thetaControl,
        'Control Alignment',
        controlClass,
        getControlColor(controlClass),
        thetaControl === null || controlClass === 'NO_CONTROL_DIRECTION',
        'No Control Direction'
      )}
    </div>
  );
}
