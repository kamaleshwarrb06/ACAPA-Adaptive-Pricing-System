import React, { useEffect, useState } from 'react';
import Sidebar from './components/Sidebar';
import TopBar from './components/TopBar';
import ProductDetailModal from './components/ProductDetailModal';
import DashboardPage from './pages/DashboardPage';
import ProductsPage from './pages/ProductsPage';
import PredictionsPage from './pages/PredictionsPage';
import AcapaAnalysisPage from './pages/AcapaAnalysisPage';
import FeedbackPage from './pages/FeedbackPage';
import StabilizationPage from './pages/StabilizationPage';

export default function App() {
  const [currentTab, setTab] = useState('dashboard');
  const [dashboardData, setDashboardData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [backendOk, setBackendOk] = useState(false);
  const [selectedProduct, setSelectedProduct] = useState(null);
  const [modalLoading, setModalLoading] = useState(false);
  const [refreshTrigger, setRefreshTrigger] = useState(0);

  // Refresh active view and dashboard data
  const refreshData = () => {
    setLoading(true);
    setRefreshTrigger((prev) => prev + 1);

    fetch('/api/health')
      .then((res) => res.json())
      .then((health) => {
        if (health.status === 'ok') {
          setBackendOk(true);
        }
      })
      .catch(() => setBackendOk(false));

    fetch('/api/dashboard/summary', { cache: 'no-store' })
      .then((res) => res.json())
      .then((data) => {
        setDashboardData(data);
        setLoading(false);
      })
      .catch((err) => {
        console.error('Error fetching dashboard summary:', err);
        setLoading(false);
      });
  };

  useEffect(() => {
    refreshData();
    // Auto-refresh summary every 20 seconds
    const interval = setInterval(refreshData, 20000);
    return () => clearInterval(interval);
  }, []);

  // When a user selects a product for in-depth inspection
  const handleSelectProduct = (productId) => {
    setModalLoading(true);
    fetch(`/api/acapa/${productId}`, { cache: 'no-store' })
      .then((res) => res.json())
      .then((data) => {
        setSelectedProduct(data);
        setModalLoading(false);
      })
      .catch((err) => {
        console.error('Error fetching product ACAPA evaluation:', err);
        setModalLoading(false);
      });
  };

  return (
    <div className="app-container">
      {/* Sidebar Navigation */}
      <Sidebar currentTab={currentTab} setTab={setTab} backendOk={backendOk} />

      {/* Main Content Area */}
      <div className="main-wrapper">
        {/* Apple-inspired Top Bar with Functional Search */}
        <TopBar
          onRefresh={refreshData}
          loading={loading}
          onNavigate={setTab}
          onSelectProduct={handleSelectProduct}
          products={dashboardData?.products}
        />

        {/* Content Body */}
        <main className="content-body">
          {currentTab === 'dashboard' && (
            <DashboardPage
              data={dashboardData}
              onSelectProduct={handleSelectProduct}
              loading={loading}
              onNavigate={setTab}
            />
          )}

          {currentTab === 'products' && (
            <ProductsPage onSelectProduct={handleSelectProduct} />
          )}

          {currentTab === 'predictions' && (
            <PredictionsPage
              onSelectProduct={handleSelectProduct}
              refreshTrigger={refreshTrigger}
              onRefreshingChange={setLoading}
            />
          )}

          {currentTab === 'acapa' && (
            <AcapaAnalysisPage onSelectProduct={handleSelectProduct} />
          )}

          {currentTab === 'stabilization' && (
            <StabilizationPage refreshTrigger={refreshTrigger} />
          )}

          {currentTab === 'feedback' && <FeedbackPage />}
        </main>
      </div>

      {/* Product Detail Modal */}
      {selectedProduct && (
        <ProductDetailModal
          product={selectedProduct}
          onClose={() => setSelectedProduct(null)}
        />
      )}
    </div>
  );
}
