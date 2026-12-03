import React from 'react';
import { Check, AlertTriangle, X } from 'lucide-react';

export default function StatusBadge({ status }) {
  const norm = (status || '').toUpperCase();

  if (norm === 'SAFE') {
    return (
      <span className="badge safe">
        <Check size={11} strokeWidth={3} />
        Safe
      </span>
    );
  }

  if (norm === 'CAUTION') {
    return (
      <span className="badge caution">
        <AlertTriangle size={11} strokeWidth={2.5} />
        Caution
      </span>
    );
  }

  return (
    <span className="badge unstable">
      <X size={11} strokeWidth={3} />
      Unstable
    </span>
  );
}
