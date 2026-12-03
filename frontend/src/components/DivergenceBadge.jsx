import React from 'react';

export default function DivergenceBadge({ level, angle }) {
  const norm = (level || '').toUpperCase();
  const angleText = angle !== undefined && angle !== null ? `${Number(angle).toFixed(1)}°` : '';

  if (norm.includes('ALIGNED')) {
    return (
      <span className="badge safe" title="Angle < 20°">
        Aligned {angleText && `• ${angleText}`}
      </span>
    );
  }

  if (norm.includes('PARTIAL')) {
    return (
      <span className="badge caution" title="20° <= Angle < 45°">
        Partial {angleText && `• ${angleText}`}
      </span>
    );
  }

  return (
    <span className="badge unstable" title="Angle >= 45°">
      Conflict {angleText && `• ${angleText}`}
    </span>
  );
}
