import React from 'react';
import { Database, AlertCircle } from 'lucide-react';

/**
 * TransactionStreamTable Component
 * Apple-inspired clean table for committed PostgreSQL state transitions,
 * event ages, freshness scores, and gradient vectors.
 */
export default function TransactionStreamTable({ events, activeWindowSeconds = 60 }) {
  if (!events || events.length === 0) {
    return (
      <div
        style={{
          background: '#f8fafc',
          border: '1px solid var(--border-subtle)',
          borderRadius: 'var(--radius-inner)',
          padding: '2.5rem 1.5rem',
          textAlign: 'center',
          color: 'var(--text-secondary)',
        }}
      >
        <AlertCircle size={24} style={{ color: 'var(--text-muted)', marginBottom: '0.5rem' }} />
        <h4 style={{ fontSize: '0.92rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '0.25rem' }}>
          No committed transaction changes in the last {activeWindowSeconds} seconds
        </h4>
        <p style={{ fontSize: '0.78rem', color: 'var(--text-muted)', maxWidth: '480px', margin: '0 auto' }}>
          No state transitions occurred within the active rolling window. The observed stream vector magnitude is 0.00.
        </p>
      </div>
    );
  }

  const formatTimestamp = (ts) => {
    if (!ts) return 'N/A';
    try {
      const d = new Date(ts);
      return d.toLocaleTimeString([], {
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
        fractionalSecondDigits: 3,
      });
    } catch {
      return ts;
    }
  };

  return (
    <div className="table-wrap">
      <table className="clean-table">
        <thead>
          <tr>
            <th>Change ID</th>
            <th>Table / Op</th>
            <th>Field Changed</th>
            <th>Transition (Old → New)</th>
            <th>Event Time</th>
            <th>Event Age</th>
            <th>Freshness</th>
            <th>Gradient Vector [P, D, I, Del]</th>
          </tr>
        </thead>
        <tbody>
          {events.map((ev) => {
            const isFresh = ev.freshness_class === 'FRESH';
            const isAging = ev.freshness_class === 'AGING';
            const badgeClass = isFresh ? 'safe' : isAging ? 'caution' : 'unstable';

            return (
              <tr key={ev.change_id}>
                <td className="font-mono" style={{ color: 'var(--text-muted)' }}>
                  #{ev.change_id}
                </td>
                <td>
                  <span className="badge neutral">
                    {ev.table_name} / {ev.operation_type}
                  </span>
                </td>
                <td className="font-mono font-bold" style={{ color: 'var(--accent-blue)' }}>
                  {ev.changed_field || 'N/A'}
                </td>
                <td className="font-mono text-xs">
                  {ev.old_value !== null ? String(ev.old_value) : 'null'} →{' '}
                  <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>
                    {ev.new_value !== null ? String(ev.new_value) : 'null'}
                  </span>
                </td>
                <td className="font-mono text-xs" style={{ color: 'var(--text-secondary)' }}>
                  {formatTimestamp(ev.transaction_event_timestamp)}
                </td>
                <td className="font-mono text-xs">
                  {ev.event_age_seconds !== null ? (
                    <span>
                      {ev.event_age_seconds < 1.0
                        ? `${ev.event_age_milliseconds}ms`
                        : `${ev.event_age_seconds.toFixed(1)}s`}
                    </span>
                  ) : (
                    'N/A'
                  )}
                </td>
                <td>
                  <span className={`badge ${badgeClass}`}>
                    {ev.freshness_score !== null ? ev.freshness_score.toFixed(3) : 'N/A'} ({ev.freshness_class})
                  </span>
                </td>
                <td className="font-mono text-xs">
                  {ev.gradient_vector ? (
                    <span title={`Magnitude: ${ev.magnitude} Direction: ${ev.direction}`}>
                      [{ev.gradient_vector.map((v) => Number(v).toFixed(2)).join(', ')}]
                    </span>
                  ) : (
                    '[0.0, 0.0, 0.0, 0.0]'
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
