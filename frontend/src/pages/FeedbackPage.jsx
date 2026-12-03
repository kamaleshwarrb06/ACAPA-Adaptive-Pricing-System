import React, { useEffect, useState } from 'react';
import { RefreshCw, Database } from 'lucide-react';
import StatusBadge from '../components/StatusBadge';

export default function FeedbackPage() {
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(true);

  // Filters
  const [selectedProduct, setSelectedProduct] = useState('');
  const [selectedBand, setSelectedBand] = useState('');
  const [selectedStatus, setSelectedStatus] = useState('');

  const fetchFeedback = () => {
    setLoading(true);
    const params = new URLSearchParams();
    if (selectedProduct) params.append('product_id', selectedProduct);
    if (selectedBand) params.append('stability_band', selectedBand);
    if (selectedStatus) params.append('feedback_status', selectedStatus);

    fetch(`/api/feedback?${params.toString()}`, { cache: 'no-store' })
      .then((res) => res.json())
      .then((data) => {
        setRecords(data);
        setLoading(false);
      })
      .catch((err) => {
        console.error('Error fetching feedback history:', err);
        setLoading(false);
      });
  };

  useEffect(() => {
    fetchFeedback();
  }, [selectedProduct, selectedBand, selectedStatus]);

  return (
    <>
      <div className="page-header">
        <div>
          <h1 className="page-title">Historical Feedback Ledger</h1>
        </div>
      </div>

      {/* Filter Bar */}
      <div className="filter-bar">
        <select
          className="filter-select"
          value={selectedProduct}
          onChange={(e) => setSelectedProduct(e.target.value)}
        >
          <option value="">All Products</option>
          <option value="1">Product #1: Smartphone</option>
          <option value="2">Product #2: Laptop</option>
          <option value="3">Product #3: Headphones</option>
        </select>

        <select
          className="filter-select"
          value={selectedBand}
          onChange={(e) => setSelectedBand(e.target.value)}
        >
          <option value="">All Stability Bands</option>
          <option value="SAFE">Safe</option>
          <option value="CAUTION">Caution</option>
          <option value="UNSTABLE">Unstable</option>
        </select>

        <select
          className="filter-select"
          value={selectedStatus}
          onChange={(e) => setSelectedStatus(e.target.value)}
        >
          <option value="">All Statuses</option>
          <option value="PENDING">Pending Resolution</option>
          <option value="EVALUATED">Evaluated</option>
        </select>

        <button className="btn btn-secondary" onClick={fetchFeedback} disabled={loading}>
          <RefreshCw size={13} className={loading ? 'spin' : ''} />
          <span>{loading ? 'Querying...' : 'Refresh Ledger'}</span>
        </button>
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">Audit Ledger Entries</h3>
          </div>
        </div>

        <div className="table-wrap">
          <table className="clean-table">
            <thead>
              <tr>
                <th>Ledger ID</th>
                <th>Product</th>
                <th>Predicted At</th>
                <th>Demand (Pred → Actual)</th>
                <th>Demand Error</th>
                <th>Delay (Pred → Actual)</th>
                <th>Delay Error</th>
                <th>Stability Score</th>
                <th>Band</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {records.map((r) => {
                const predTime = new Date(r.predicted_at).toLocaleTimeString([], {
                  month: 'short',
                  day: 'numeric',
                  hour: '2-digit',
                  minute: '2-digit',
                });
                const isEvaluated = r.feedback_status === 'EVALUATED';

                return (
                  <tr key={r.ledger_id}>
                    <td className="text-muted">#{r.ledger_id}</td>
                    <td style={{ fontWeight: 600, color: 'var(--text-primary)' }}>
                      {r.product_name}
                    </td>
                    <td className="text-xs" style={{ color: 'var(--text-secondary)' }}>
                      {predTime}
                    </td>
                    <td>
                      {r.predicted_demand?.toFixed(1)} →{' '}
                      {isEvaluated ? (
                        r.actual_demand?.toFixed(1)
                      ) : (
                        <span style={{ color: 'var(--text-muted)' }}>[Pending]</span>
                      )}
                    </td>
                    <td
                      style={{
                        color: isEvaluated && r.demand_error > 5 ? 'var(--unstable-text)' : 'inherit',
                      }}
                    >
                      {isEvaluated && r.demand_error !== null ? (
                        r.demand_error.toFixed(2)
                      ) : (
                        <span style={{ color: 'var(--text-muted)' }}>—</span>
                      )}
                    </td>
                    <td>
                      {r.predicted_delay?.toFixed(1)}m →{' '}
                      {isEvaluated ? (
                        `${r.actual_delay?.toFixed(1)}m`
                      ) : (
                        <span style={{ color: 'var(--text-muted)' }}>[Pending]</span>
                      )}
                    </td>
                    <td>
                      {isEvaluated && r.delivery_error !== null ? (
                        `${r.delivery_error.toFixed(2)}m`
                      ) : (
                        <span style={{ color: 'var(--text-muted)' }}>—</span>
                      )}
                    </td>
                    <td style={{ fontWeight: 600 }}>
                      {r.stability_score?.toFixed(3)}
                    </td>
                    <td>
                      <StatusBadge status={r.stability_band} />
                    </td>
                    <td>
                      <span className={`badge ${isEvaluated ? 'safe' : 'neutral'}`}>
                        {isEvaluated ? 'Evaluated' : 'Pending'}
                      </span>
                    </td>
                  </tr>
                );
              })}
              {records.length === 0 && (
                <tr>
                  <td
                    colSpan="10"
                    style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-muted)' }}
                  >
                    {loading ? 'Querying ledger records...' : 'No feedback records found matching filter.'}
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
