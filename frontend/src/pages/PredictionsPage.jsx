import React, { useEffect, useState } from 'react';
import { ArrowUpRight, RefreshCw, AlertCircle, Cpu, ArrowRight } from 'lucide-react';

export default function PredictionsPage({ onSelectProduct, refreshTrigger, onRefreshingChange }) {
  const [predictions, setPredictions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchPredictions = () => {
    setLoading(true);
    setError(null);
    if (onRefreshingChange) onRefreshingChange(true);

    fetch('/api/predictions', {
      cache: 'no-store',
      headers: {
        'Cache-Control': 'no-cache',
        Pragma: 'no-cache',
      },
    })
      .then((res) => {
        if (!res.ok) {
          throw new Error(`FastAPI returned HTTP ${res.status}: ${res.statusText}`);
        }
        return res.json();
      })
      .then((data) => {
        setPredictions(data);
        setLoading(false);
        if (onRefreshingChange) onRefreshingChange(false);
      })
      .catch((err) => {
        console.error('Error fetching fresh predictions:', err);
        setError(err.message || 'Failed to fetch predictions from /api/predictions');
        setLoading(false);
        if (onRefreshingChange) onRefreshingChange(false);
      });
  };

  useEffect(() => {
    fetchPredictions();
  }, [refreshTrigger]);

  return (
    <>
      <div className="page-header">
        <div>
          <h1 className="page-title">Machine Learning Predictions</h1>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">AI Inference Telemetry</h3>
          </div>
          <button
            className="btn btn-secondary"
            onClick={fetchPredictions}
            disabled={loading}
            title="Query FastAPI /api/predictions for fresh model inference"
          >
            <RefreshCw size={13} className={loading ? 'spin' : ''} />
            <span>{loading ? 'Re-evaluating...' : 'Refresh Predictions'}</span>
          </button>
        </div>

        {/* Error Callout */}
        {error && (
          <div
            className="explanation-box unstable"
            style={{
              margin: '0 1.5rem 1rem',
              display: 'flex',
              alignItems: 'center',
              gap: '0.65rem',
            }}
          >
            <AlertCircle size={16} style={{ flexShrink: 0 }} />
            <div>
              <strong>Prediction Fetch Error:</strong> {error}. Stale data has been cleared.
            </div>
          </div>
        )}

        {/* Refreshing Banner */}
        {loading && predictions.length > 0 && (
          <div
            style={{
              padding: '0.5rem 1.5rem',
              background: 'var(--accent-blue-light)',
              color: 'var(--accent-blue)',
              fontSize: '0.78rem',
              display: 'flex',
              alignItems: 'center',
              gap: '0.5rem',
              borderBottom: '1px solid var(--border-subtle)',
            }}
          >
            <RefreshCw size={12} className="spin" />
            <span>Executing live XGBoost inferences (GET /api/predictions)...</span>
          </div>
        )}

        <div className="table-wrap">
          <table className="clean-table">
            <thead>
              <tr>
                <th>Product</th>
                <th>Demand (Current → Forecast)</th>
                <th>Inventory</th>
                <th>Stockout Risk (p)</th>
                <th>Delay (Current → Forecast)</th>
                <th>Inference Time</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {predictions.map((p) => {
                const stockoutPct = (Number(p.stockout_probability) * 100).toFixed(2);
                const isRisk = p.stockout_risk || Number(stockoutPct) > 30;
                const timeStr = p.predicted_at
                  ? new Date(p.predicted_at).toLocaleTimeString()
                  : 'Live';

                return (
                  <tr
                    key={p.product_id}
                    style={{ cursor: 'pointer' }}
                    onClick={() => onSelectProduct(p.product_id)}
                  >
                    <td style={{ fontWeight: 600, color: 'var(--text-primary)' }}>
                      {p.product_name}
                    </td>
                    <td>
                      <span>{p.current_demand}</span>
                      <span style={{ color: 'var(--text-muted)', margin: '0 0.4rem' }}>→</span>
                      <span style={{ fontWeight: 700, color: 'var(--accent-blue)' }}>
                        {p.predicted_future_demand}
                      </span>
                    </td>
                    <td>{p.inventory} units</td>
                    <td>
                      <span className={`badge ${isRisk ? 'unstable' : 'safe'}`}>
                        {stockoutPct}% {p.stockout_risk && '• High Risk'}
                      </span>
                    </td>
                    <td>
                      <span>{p.current_delivery_delay}m</span>
                      <span style={{ color: 'var(--text-muted)', margin: '0 0.4rem' }}>→</span>
                      <span style={{ fontWeight: 600 }}>{p.predicted_delivery_delay}m</span>
                    </td>
                    <td className="text-xs" style={{ color: 'var(--text-muted)' }}>
                      {timeStr}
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
                );
              })}
              {predictions.length === 0 && (
                <tr>
                  <td
                    colSpan="7"
                    style={{
                      textAlign: 'center',
                      padding: '2rem',
                      color: 'var(--text-muted)',
                    }}
                  >
                    {loading
                      ? 'Executing XGBoost inference pipelines...'
                      : error
                      ? 'Failed to load predictions.'
                      : 'No forecast data available.'}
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
