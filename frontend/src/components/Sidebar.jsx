import React, { useState } from 'react';
import {
  LayoutDashboard,
  Package,
  Cpu,
  Activity,
  History,
  Sliders,
  ChevronLeft,
  ChevronRight
} from 'lucide-react';

export default function Sidebar({ currentTab, setTab, backendOk }) {
  // Sidebar collapse state with localStorage persistence
  const [isCollapsed, setIsCollapsed] = useState(() => {
    try {
      return localStorage.getItem('acapa_sidebar_collapsed') === 'true';
    } catch {
      return false;
    }
  });

  const toggleCollapse = () => {
    setIsCollapsed((prev) => {
      const next = !prev;
      try {
        localStorage.setItem('acapa_sidebar_collapsed', String(next));
      } catch (e) {
        console.warn('Could not save sidebar state to localStorage', e);
      }
      return next;
    });
  };

  const navItems = [
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { id: 'products', label: 'Products Catalog', icon: Package },
    { id: 'predictions', label: 'AI Inference Engine', icon: Cpu },
    { id: 'acapa', label: 'ACAPA Stability Analysis', icon: Activity },
    { id: 'stabilization', label: 'Transaction Stabilization', icon: Sliders },
    { id: 'feedback', label: 'Feedback Ledger', icon: History },
  ];

  return (
    <aside className={`sidebar ${isCollapsed ? 'collapsed' : ''}`}>
      {/* Sidebar Header with ACAPA Brand and Subtle Collapse Control */}
      <div className="sidebar-header">
        <div className="brand-group">
          <div className="brand-icon-box" title="ACAPA Pricing Intelligence">
            <Activity size={20} strokeWidth={2.5} />
          </div>
          {!isCollapsed && (
            <div className="brand-text-group">
              <div className="brand-title">ACAPA</div>
              <div className="brand-subtitle">Pricing Intelligence</div>
            </div>
          )}
        </div>

        {/* Subtle Chevron Collapse Toggle */}
        <button
          type="button"
          className="sidebar-toggle-btn"
          onClick={toggleCollapse}
          title={isCollapsed ? 'Expand navigation sidebar' : 'Collapse navigation sidebar'}
          aria-label={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {isCollapsed ? <ChevronRight size={15} /> : <ChevronLeft size={15} />}
        </button>
      </div>

      {/* Navigation Links */}
      <nav className="sidebar-nav">
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = currentTab === item.id;
          return (
            <button
              key={item.id}
              className={`nav-item ${isActive ? 'active' : ''}`}
              onClick={() => setTab(item.id)}
              title={item.label}
              aria-label={item.label}
            >
              <Icon size={18} className="nav-icon" />
              {!isCollapsed && <span className="nav-label">{item.label}</span>}
            </button>
          );
        })}
      </nav>

      {/* Telemetry & System Indicator Footer */}
      <div className="sidebar-footer">
        {!isCollapsed ? (
          <>
            <div className="telemetry-indicator">
              <div className="system-status-badge">
                <div className={`status-dot ${backendOk ? '' : 'error'}`} />
                <span>{backendOk ? 'SYSTEM ONLINE' : 'DISCONNECTED'}</span>
              </div>
              <div className="system-meta-text">
                PGSQL 5432 &bull; XGBOOST LIVE
              </div>
            </div>
            <div className="version-tag">Prototype v1.0 &bull; Advisory Mode</div>
          </>
        ) : (
          <div
            className="collapsed-telemetry-badge"
            title={backendOk ? 'System Online (PGSQL 5432 • XGBoost Live)' : 'System Disconnected'}
          >
            <div className={`status-dot ${backendOk ? '' : 'error'}`} />
          </div>
        )}
      </div>
    </aside>
  );
}
