import React, { useEffect, useState } from 'react';
import { ArrowUpRight } from 'lucide-react';

export default function ProductsPage({ onSelectProduct }) {
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch('/api/products', { cache: 'no-store' })
      .then((res) => res.json())
      .then((data) => {
        setProducts(data);
        setLoading(false);
      })
      .catch((err) => {
        console.error('Error fetching products:', err);
        setLoading(false);
      });
  }, []);

  return (
    <>
      <div className="page-header">
        <div>
          <h1 className="page-title">PostgreSQL Product Inventory</h1>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">Live Product Records</h3>
            
          </div>
          <span className="badge neutral">
            PGSQL: 5432 • {products.length} Records
          </span>
        </div>

        <div className="table-wrap">
          <table className="clean-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Product Name</th>
                <th>Current Price</th>
                <th>Inventory</th>
                <th>Demand Score</th>
                <th>Fulfillment Delay</th>
                <th>Confirmed Sales (1h)</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {products.map((p) => (
                <tr
                  key={p.product_id}
                  style={{ cursor: 'pointer' }}
                  onClick={() => onSelectProduct(p.product_id)}
                >
                  <td className="text-muted">#{p.product_id}</td>
                  <td style={{ fontWeight: 600, color: 'var(--text-primary)' }}>
                    {p.product_name}
                  </td>
                  <td style={{ fontWeight: 600 }}>
                    ₹{Number(p.current_price).toLocaleString('en-IN')}
                  </td>
                  <td>{p.inventory} units</td>
                  <td>{p.demand_score} / 100</td>
                  <td>{p.delivery_delay_minutes} min</td>
                  <td>{p.sales_quantity}</td>
                  <td>
                    <button
                      className="btn btn-secondary"
                      style={{ padding: '0.25rem 0.55rem', fontSize: '0.72rem' }}
                    >
                      Inspect <ArrowUpRight size={11} />
                    </button>
                  </td>
                </tr>
              ))}
              {products.length === 0 && (
                <tr>
                  <td
                    colSpan="8"
                    style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-muted)' }}
                  >
                    {loading ? 'Querying PostgreSQL state records...' : 'No products found.'}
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
