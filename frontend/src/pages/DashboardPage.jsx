import React, { useEffect, useState } from 'react';
import {
  Package,
  Activity,
  Sliders,
  Database,
  ArrowRight,
  Info,
  ChevronRight,
  CheckCircle2,
  AlertTriangle,
  Clock,
  Sparkles
} from 'lucide-react';
import StatusBadge from '../components/StatusBadge';
import DivergenceBadge from '../components/DivergenceBadge';

export default function DashboardPage({ data, onSelectProduct, loading, onNavigate }) {
  const [acapaData, setAcapaData] = useState([]);
  const [stabilizationMap, setStabilizationMap] = useState({});

  // Fetch full ACAPA evaluations and stabilization summaries
  useEffect(() => {
    fetch('/api/acapa', { cache: 'no-store' })
      .then((res) => res.json())
      .then((items) => setAcapaData(items))
      .catch((err) => console.error('Error fetching ACAPA items:', err));

    fetch('/api/stabilization/summary', { cache: 'no-store' })
      .then((res) => res.json())
      .then((items) => {
        const map = {};
        if (Array.isArray(items)) {
          items.forEach((item) => {
            if (item.product_id) map[item.product_id] = item;
          });
        }
        setStabilizationMap(map);
      })
      .catch((err) => console.error('Error fetching stabilization summary:', err));
  }, [data]);

  const summary = data?.summary || {
    total_products: acapaData.length || 3,
    safe_count: acapaData.filter((x) => x.stability_band === 'SAFE').length,
    caution_count: acapaData.filter((x) => x.stability_band === 'CAUTION').length,
    unstable_count: acapaData.filter((x) => x.stability_band === 'UNSTABLE').length,
  };

  const stabValues = Object.values(stabilizationMap);
  const allowCount = stabValues.filter((x) => x.envelope_decision === 'ALLOW').length;
  const limitCount = stabValues.filter((x) => x.envelope_decision === 'LIMIT').length;
  const holdCount = stabValues.filter((x) => x.envelope_decision === 'HOLD').length;

  const displayProducts = acapaData.length > 0 ? acapaData : (data?.products || []);

  // Compute average stability score
  const avgStability = displayProducts.length > 0
    ? (displayProducts.reduce((acc, p) => acc + Number(p.stability_score || 0), 0) / displayProducts.length).toFixed(2)
    : '0.84';



  const getAuthorityBadge = (decision) => {
    switch (decision) {
      case 'ALLOW':
        return <span className="badge safe">Allow</span>;
      case 'LIMIT':
        return <span className="badge caution">Limit</span>;
      case 'HOLD':
      default:
        return <span className="badge unstable">Hold</span>;
    }
  };

  // Calculate donut chart segments
  const total = summary.total_products || 3;
  const safeCount = summary.safe_count || 0;
  const cautionCount = summary.caution_count || 0;
  const unstableCount = summary.unstable_count || 0;

  const radius = 40;
  const circumference = 2 * Math.PI * radius;
  const safeOffset = circumference * (1 - safeCount / total);
  const cautionOffset = circumference * (1 - cautionCount / total);
  const unstableOffset = circumference * (1 - unstableCount / total);

  // Recent activity list
  const recentActivities = data?.recent_activity || [
    {
      id: 1,
      title: 'Demand updated: 88 → 92',
      product: 'Smartphone (#1)',
      type: 'demand',
      time: '2m ago'
    },
    {
      id: 2,
      title: 'Inventory updated: 80 → 75 units',
      product: 'Smartphone (#1)',
      type: 'inventory',
      time: '12m ago'
    },
    {
      id: 3,
      title: 'Delivery delay recalculated: 20 → 22 min',
      product: 'Laptop (#2)',
      type: 'delivery',
      time: '34m ago'
    },
    {
      id: 4,
      title: 'Candidate price simulated: ₹49,400',
      product: 'Smartphone (#1)',
      type: 'price',
      time: '1h ago'
    }
  ];

  return (
    <>
      {/* 1. Header */}
      <div className="page-header">
        <div>
          <h1 className="page-title">ACAPA Pricing Intelligence</h1>
        </div>
      </div>

      {/* 2. Advisory / Safeguard Notice */}
      <div className="advisory-card">
        <div className="advisory-icon-wrap">
          <AlertTriangle size={18} />
        </div>
        <div>
          <div className="advisory-title">Advisory Mode Active</div>
          <div className="advisory-text">
            Decision support only — automatic database price updates are disabled. Permitted candidate prices require operator validation.
          </div>
        </div>
      </div>

      {/* 3. Four Top Metric Cards */}
      <div className="summary-grid">
        {/* Card 1: Monitored Products */}
        <div className="summary-card">
          <div className="summary-icon-tile blue">
            <Package size={22} />
          </div>
          <div className="summary-details">
            <span className="summary-label">Monitored Products</span>
            <span className="summary-card-value">{total} Products</span>
            <span className="summary-subtext">100% active catalog</span>
          </div>
        </div>

        {/* Card 2: Prediction Stability */}
        <div className="summary-card">
          <div className="summary-icon-tile green">
            <Activity size={22} />
          </div>
          <div className="summary-details">
            <span className="summary-label">Prediction Stability</span>
            <span className="summary-card-value">{avgStability}</span>
            <span className="summary-subtext">Average Stability</span>
            <div
              className="summary-pill-group"
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '0.65rem',
                fontSize: '0.72rem',
                whiteSpace: 'nowrap',
                marginTop: '0.5rem',
              }}
            >
              <span className="dot-label" style={{ fontSize: '0.72rem', display: 'inline-flex', alignItems: 'center', gap: '0.3rem' }}>
                <span className="dot safe" /> {safeCount} Safe
              </span>
              <span className="dot-label" style={{ fontSize: '0.72rem', display: 'inline-flex', alignItems: 'center', gap: '0.3rem' }}>
                <span className="dot caution" /> {cautionCount} Caution
              </span>
              <span className="dot-label" style={{ fontSize: '0.72rem', display: 'inline-flex', alignItems: 'center', gap: '0.3rem' }}>
                <span className="dot unstable" /> {unstableCount} Unstable
              </span>
            </div>
          </div>
        </div>

        {/* Card 3: Transactional Authority (Shared summary-card-value, single-line 0 Allow • 0 Limit) */}
        <div className="summary-card">
          <div className="summary-icon-tile teal">
            <Sliders size={22} />
          </div>
          <div className="summary-details">
            <span className="summary-label">Transactional Authority</span>
            <span className="summary-card-value">{allowCount} Allow • {limitCount} Limit</span>
            <span className="summary-subtext">{holdCount} Hold actions enforced</span>
          </div>
        </div>

        {/* Card 4: Operating System Status */}
        <div className="summary-card">
          <div className="summary-icon-tile purple">
            <Database size={22} />
          </div>
          <div className="summary-details">
            <span className="summary-label">System Status</span>
            <span className="summary-card-value">Connected</span>
            <span className="summary-subtext">PGSQL 5432 • XGBoost Live</span>
          </div>
        </div>
      </div>

      {/* 4. Monitored Products Overview Section */}
      <div>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', marginBottom: '1rem' }}>
          <div>
            <h2 className="card-title" style={{ fontSize: '1.2rem' }}>Monitored Products</h2>
            
          </div>
          <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
            Click card to inspect full ACAPA evaluation
          </span>
        </div>

        <div className="product-cards-grid">
          {displayProducts.map((p) => {
            const priceFormatted = `₹${Number(p.current_price || p.price || 0).toLocaleString('en-IN')}`;
            const theta = p.conflict_angle !== undefined ? Number(p.conflict_angle).toFixed(1) : '-';
            const sVal = p.stability_score !== undefined ? Number(p.stability_score).toFixed(3) : '-';

            const stabInfo = stabilizationMap[p.product_id];
            const decision = stabInfo?.envelope_decision || 'HOLD';
            const permittedFormatted = stabInfo?.permitted_price
              ? `₹${Number(stabInfo.permitted_price).toLocaleString('en-IN')}`
              : priceFormatted;

            return (
              <div
                key={p.product_id}
                className="product-overview-card"
                onClick={() => onSelectProduct(p.product_id)}
              >
                {/* Product Identity Header (Item 3: No decorative product icons, clean start, retain right chevron) */}
                <div className="product-card-top">
                  <div className="product-identity">
                    <div>
                      <div className="product-name-title">{p.product_name}</div>
                      <div className="product-id-tag">#{p.product_id} • Electronics</div>
                    </div>
                  </div>
                  <ChevronRight size={16} color="var(--text-muted)" />
                </div>

                {/* Metrics Table (Item 13: Divergence Angle, Stability Score without symbols; Item 14: clean sans-serif) */}
                <div className="product-metrics-table">
                  <div className="p-metric-row">
                    <span className="p-metric-k">Current Price</span>
                    <span className="p-metric-v">{priceFormatted}</span>
                  </div>
                  <div className="p-metric-row">
                    <span className="p-metric-k">Physical Inventory</span>
                    <span className="p-metric-v">{p.inventory} units</span>
                  </div>
                  <div className="p-metric-row">
                    <span className="p-metric-k">Demand Score</span>
                    <span className="p-metric-v">{p.demand_score || p.demand} / 100</span>
                  </div>
                  <div className="p-metric-row">
                    <span className="p-metric-k">Divergence Angle</span>
                    <span className="p-metric-v">{theta}°</span>
                  </div>
                  <div className="p-metric-row">
                    <span className="p-metric-k">Stability Score</span>
                    <span className="p-metric-v" style={{ color: p.stability_band === 'SAFE' ? 'var(--safe-text)' : p.stability_band === 'CAUTION' ? 'var(--caution-text)' : 'var(--unstable-text)' }}>
                      {sVal}
                    </span>
                  </div>
                  <div className="p-metric-row">
                    <span className="p-metric-k">Permitted Price</span>
                    <span className="p-metric-v" style={{ color: 'var(--accent-blue)' }}>
                      {permittedFormatted}
                    </span>
                  </div>
                </div>

                <div className="product-badges-row">
                  <StatusBadge status={p.stability_band} />
                  {getAuthorityBadge(decision)}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* 5. Bottom Grid: Recent Activity + Stability Distribution & Quick Actions */}
      <div className="dashboard-bottom-grid">
        {/* Left: Recent Activity Feed from PostgreSQL change_log */}
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">Recent Activity</h3>
              
            </div>
            <Clock size={16} color="var(--text-muted)" />
          </div>

          <div className="activity-list">
            {recentActivities.map((act) => (
              <div key={act.id || act.change_id} className="activity-item">
                <div className="activity-left">
                  <span className={`activity-dot ${act.type || 'system'}`} />
                  <div>
                    <div className="activity-title">{act.title || `${act.field}: ${act.old_value} → ${act.new_value}`}</div>
                    <div className="activity-product">{act.product || act.product_name}</div>
                  </div>
                </div>
                <span className="activity-time">{act.time || 'recent'}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Right: Stability Distribution & Quick Actions */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
          {/* Stability Distribution Donut */}
          <div className="card">
            <div className="card-header">
              <div>
                <h3 className="card-title">Stability Distribution</h3>
                
              </div>
            </div>

            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-around', padding: '0.5rem 0' }}>
              <div style={{ position: 'relative', width: '100px', height: '100px' }}>
                <svg width="100" height="100" viewBox="0 0 100 100">
                  <circle
                    cx="50"
                    cy="50"
                    r={radius}
                    fill="none"
                    stroke="#f1f5f9"
                    strokeWidth="12"
                  />
                  {/* Safe Arc */}
                  {safeCount > 0 && (
                    <circle
                      cx="50"
                      cy="50"
                      r={radius}
                      fill="none"
                      stroke="var(--safe-text)"
                      strokeWidth="12"
                      strokeDasharray={circumference}
                      strokeDashoffset={safeOffset}
                      strokeLinecap="round"
                      transform="rotate(-90 50 50)"
                    />
                  )}
                </svg>
                <div
                  style={{
                    position: 'absolute',
                    inset: 0,
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center',
                    justifyContent: 'center',
                  }}
                >
                  <span style={{ fontSize: '1.1rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                    {total}
                  </span>
                  <span style={{ fontSize: '0.62rem', color: 'var(--text-muted)' }}>Products</span>
                </div>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
                <span className="dot-label">
                  <span className="dot safe" /> {safeCount} Safe ({(safeCount / total * 100).toFixed(0)}%)
                </span>
                <span className="dot-label">
                  <span className="dot caution" /> {cautionCount} Caution ({(cautionCount / total * 100).toFixed(0)}%)
                </span>
                <span className="dot-label">
                  <span className="dot unstable" /> {unstableCount} Unstable ({(unstableCount / total * 100).toFixed(0)}%)
                </span>
              </div>
            </div>
          </div>

          {/* Quick Actions Navigation */}
          <div className="card">
            <div className="card-header">
              <div>
                <h3 className="card-title">Quick Actions</h3>
                
              </div>
            </div>

            <div className="quick-action-list">
              <button
                className="quick-action-item"
                onClick={() => onNavigate && onNavigate('stabilization')}
              >
                <div className="quick-action-left">
                  <Sliders size={16} color="var(--accent-blue)" />
                  <span>Transaction Stabilization Console</span>
                </div>
                <ArrowRight size={14} color="var(--text-muted)" />
              </button>

              <button
                className="quick-action-item"
                onClick={() => onNavigate && onNavigate('predictions')}
              >
                <div className="quick-action-left">
                  <Activity size={16} color="var(--safe-text)" />
                  <span>AI Predictions & Inference Telemetry</span>
                </div>
                <ArrowRight size={14} color="var(--text-muted)" />
              </button>

              <button
                className="quick-action-item"
                onClick={() => onNavigate && onNavigate('feedback')}
              >
                <div className="quick-action-left">
                  <Database size={16} color="var(--caution-text)" />
                  <span>Historical Feedback Ledger</span>
                </div>
                <ArrowRight size={14} color="var(--text-muted)" />
              </button>
            </div>
          </div>
        </div>
      </div>
    </>
  );
}
