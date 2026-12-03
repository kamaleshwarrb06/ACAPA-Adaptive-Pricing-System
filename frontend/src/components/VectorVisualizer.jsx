import React from 'react';

/**
 * VectorVisualizer Component
 * Responsive, properly-scaled two-vector diagram and structured component comparison
 * for State–Prediction Angular Divergence.
 */
export default function VectorVisualizer({
  stateVector,
  predictionVector,
  conflictAngle,
  conflictLevel,
}) {
  const sVec = stateVector || [0, 0, 0];
  const pVec = predictionVector || [0, 0, 0];
  const angle = conflictAngle !== undefined && conflictAngle !== null ? Number(conflictAngle) : 0;

  // Humanize conflict classification
  const getHumanConflictLevel = (lvl, ang) => {
    if (!lvl) {
      if (ang < 20) return 'Aligned';
      if (ang < 45) return 'Partial Divergence';
      return 'Conflict';
    }
    const upper = lvl.toUpperCase();
    if (upper.includes('ALIGNED')) return 'Aligned';
    if (upper.includes('PARTIAL')) return 'Partial Divergence';
    return 'Conflict';
  };

  const humanLevel = getHumanConflictLevel(conflictLevel, angle);
  const badgeClass =
    humanLevel === 'Aligned'
      ? 'safe'
      : humanLevel === 'Partial Divergence'
      ? 'caution'
      : 'unstable';

  const components = [
    {
      label: 'Demand Signal',
      stateVal: sVec[0] !== undefined ? Number(sVec[0]) : 0,
      predVal: pVec[0] !== undefined ? Number(pVec[0]) : 0,
      detail: 'Normalized demand velocity',
    },
    {
      label: 'Inventory Risk',
      stateVal: sVec[1] !== undefined ? Number(sVec[1]) : 0,
      predVal: pVec[1] !== undefined ? Number(pVec[1]) : 0,
      detail: 'Stock depletion vs stockout risk',
    },
    {
      label: 'Delay Signal',
      stateVal: sVec[2] !== undefined ? Number(sVec[2]) : 0,
      predVal: pVec[2] !== undefined ? Number(pVec[2]) : 0,
      detail: 'Normalized fulfillment latency',
    },
  ];

  // SVG Geometry Settings
  const clampedAngle = Math.min(Math.max(angle, 0), 90);
  const angleRad = (clampedAngle * Math.PI) / 180;

  const originX = 50;
  const originY = 160;
  const vectorLength = 160;

  // Prediction Vector (along horizontal baseline)
  const pEndX = originX + vectorLength;
  const pEndY = originY;

  // State Vector (angled upward by angleRad)
  const sEndX = originX + vectorLength * Math.cos(angleRad);
  const sEndY = originY - vectorLength * Math.sin(angleRad);

  // Arc for divergence angle
  const arcRadius = 70;
  const arcStartX = originX + arcRadius;
  const arcStartY = originY;
  const arcEndX = originX + arcRadius * Math.cos(angleRad);
  const arcEndY = originY - arcRadius * Math.sin(angleRad);

  // Angle text placement (midway along the arc)
  const midAngleRad = angleRad / 2;
  const labelDist = arcRadius + 22;
  const labelX = originX + labelDist * Math.cos(midAngleRad);
  const labelY = originY - labelDist * Math.sin(midAngleRad);

  const arcColor =
    clampedAngle >= 45 ? '#e11d48' : clampedAngle >= 20 ? '#d97706' : '#059669';

  return (
    <div style={{ marginTop: '0.5rem', display: 'flex', flexDirection: 'column', gap: '1rem' }}>
      {/* Top Banner: Divergence Header */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          padding: '0.85rem 1.25rem',
          background: '#f8fafc',
          border: '1px solid var(--border-subtle)',
          borderRadius: 'var(--radius-inner)',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <div>
            <span style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', display: 'block' }}>
              State–Prediction Divergence
            </span>
            <div style={{ display: 'flex', alignItems: 'baseline', gap: '0.65rem' }}>
              <span style={{ fontSize: '1.65rem', fontWeight: 700, color: 'var(--text-primary)', lineHeight: 1.1 }}>
                {angle.toFixed(1)}°
              </span>
              <span className={`badge ${badgeClass}`} style={{ fontSize: '0.72rem' }}>
                {humanLevel}
              </span>
            </div>
          </div>
        </div>

        <div style={{ display: 'flex', gap: '1.25rem', fontSize: '0.78rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
            <span style={{ width: 10, height: 10, borderRadius: 2, backgroundColor: '#2563eb' }} />
            <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>State Vector</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
            <span style={{ width: 10, height: 10, borderRadius: 2, backgroundColor: '#6366f1' }} />
            <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>Prediction Vector</span>
          </div>
        </div>
      </div>

      {/* Main Grid: SVG Geometry + Structured Component Rows */}
      <div style={{ display: 'grid', gridTemplateColumns: '1.15fr 0.85fr', gap: '1.25rem', alignItems: 'stretch' }}>
        {/* Left: Responsive Vector Geometry Diagram */}
        <div
          style={{
            background: '#ffffff',
            border: '1px solid var(--border-subtle)',
            borderRadius: 'var(--radius-inner)',
            padding: '1.25rem',
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'center',
            alignItems: 'center',
          }}
        >
          <svg
            viewBox="0 0 300 195"
            style={{ width: '100%', maxWidth: '340px', height: 'auto', overflow: 'visible' }}
          >
            <defs>
              {/* State Vector Arrowhead */}
              <marker
                id="state-arrow"
                viewBox="0 0 10 10"
                refX="7"
                refY="5"
                markerWidth="6"
                markerHeight="6"
                orient="auto-start-reverse"
              >
                <path d="M 0 1 L 10 5 L 0 9 z" fill="#2563eb" />
              </marker>
              {/* Prediction Vector Arrowhead */}
              <marker
                id="pred-arrow"
                viewBox="0 0 10 10"
                refX="7"
                refY="5"
                markerWidth="6"
                markerHeight="6"
                orient="auto-start-reverse"
              >
                <path d="M 0 1 L 10 5 L 0 9 z" fill="#6366f1" />
              </marker>
            </defs>

            {/* Coordinate Grid / Axis lines */}
            <line
              x1={originX}
              y1={originY}
              x2={originX + 190}
              y2={originY}
              stroke="#e2e8f0"
              strokeWidth="1.5"
              strokeDasharray="3 3"
            />
            <line
              x1={originX}
              y1={originY}
              x2={originX}
              y2={originY - 145}
              stroke="#e2e8f0"
              strokeWidth="1.5"
              strokeDasharray="3 3"
            />

            {/* Angular Arc */}
            {clampedAngle > 0 && (
              <path
                d={`M ${arcStartX} ${arcStartY} A ${arcRadius} ${arcRadius} 0 0 0 ${arcEndX} ${arcEndY}`}
                fill="none"
                stroke={arcColor}
                strokeWidth="2.5"
                strokeLinecap="round"
              />
            )}

            {/* Angle Value Label */}
            {clampedAngle > 3 && (
              <text
                x={labelX}
                y={labelY}
                textAnchor="middle"
                dominantBaseline="central"
                fill={arcColor}
                fontSize="13"
                fontWeight="700"
                fontFamily="var(--font-mono)"
              >
                {angle.toFixed(1)}°
              </text>
            )}

            {/* Prediction Vector (Horizontal) */}
            <line
              x1={originX}
              y1={originY}
              x2={pEndX}
              y2={pEndY}
              stroke="#6366f1"
              strokeWidth="3"
              strokeLinecap="round"
              markerEnd="url(#pred-arrow)"
            />
            <text
              x={pEndX}
              y={pEndY + 18}
              textAnchor="end"
              fill="#4f46e5"
              fontSize="12"
              fontWeight="600"
            >
              Prediction Vector
            </text>

            {/* State Vector (Angled) */}
            <line
              x1={originX}
              y1={originY}
              x2={sEndX}
              y2={sEndY}
              stroke="#2563eb"
              strokeWidth="3"
              strokeLinecap="round"
              markerEnd="url(#state-arrow)"
            />
            <text
              x={sEndX + (clampedAngle > 60 ? 8 : -8)}
              y={sEndY - 10}
              textAnchor={clampedAngle > 60 ? 'start' : 'middle'}
              fill="#1d4ed8"
              fontSize="12"
              fontWeight="600"
            >
              State Vector
            </text>

            {/* Origin Node */}
            <circle cx={originX} cy={originY} r="4.5" fill="#0f172a" />
            <text
              x={originX - 10}
              y={originY + 16}
              textAnchor="middle"
              fill="var(--text-muted)"
              fontSize="11"
            >
              (0,0)
            </text>
          </svg>
        </div>

        {/* Right: Structured Component Rows (Item 10) */}
        <div
          style={{
            background: '#ffffff',
            border: '1px solid var(--border-subtle)',
            borderRadius: 'var(--radius-inner)',
            padding: '1.25rem',
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'space-between',
            gap: '0.85rem',
          }}
        >
          <div>
            <h5
              style={{
                fontSize: '0.82rem',
                fontWeight: 600,
                color: 'var(--text-primary)',
                marginBottom: '0.75rem',
                paddingBottom: '0.4rem',
                borderBottom: '1px solid var(--border-subtle)',
              }}
            >
              Normalized Signals [0.00 – 1.00]
            </h5>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.9rem' }}>
              {components.map((c, idx) => (
                <div key={idx} style={{ display: 'flex', flexDirection: 'column', gap: '0.35rem' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-primary)' }}>
                      {c.label}
                    </span>
                    <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>{c.detail}</span>
                  </div>

                  {/* State Row */}
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: '0.78rem' }}>
                    <span style={{ color: 'var(--text-secondary)', width: '80px' }}>State</span>
                    <div style={{ flex: 1, margin: '0 0.65rem', background: '#f1f5f9', height: '6px', borderRadius: '3px', overflow: 'hidden' }}>
                      <div style={{ width: `${Math.min(c.stateVal * 100, 100)}%`, background: '#2563eb', height: '100%' }} />
                    </div>
                    <span className="font-mono" style={{ fontWeight: 600, width: '48px', textAlign: 'right' }}>
                      {c.stateVal.toFixed(3)}
                    </span>
                  </div>

                  {/* Prediction Row */}
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: '0.78rem' }}>
                    <span style={{ color: 'var(--text-secondary)', width: '80px' }}>Prediction</span>
                    <div style={{ flex: 1, margin: '0 0.65rem', background: '#f1f5f9', height: '6px', borderRadius: '3px', overflow: 'hidden' }}>
                      <div style={{ width: `${Math.min(c.predVal * 100, 100)}%`, background: '#6366f1', height: '100%' }} />
                    </div>
                    <span className="font-mono" style={{ fontWeight: 600, width: '48px', textAlign: 'right' }}>
                      {c.predVal.toFixed(3)}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
