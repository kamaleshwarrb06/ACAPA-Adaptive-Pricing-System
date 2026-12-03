import React, { useState, useEffect, useRef } from 'react';
import { Search, RefreshCw, X, ArrowUpRight } from 'lucide-react';

export default function TopBar({ onRefresh, loading, onNavigate, onSelectProduct, products = [] }) {
  const [timeString, setTimeString] = useState('');
  const [query, setQuery] = useState('');
  const [isOpen, setIsOpen] = useState(false);
  const [selectedIndex, setSelectedIndex] = useState(0);
  const [localProducts, setLocalProducts] = useState([]);
  const searchWrapRef = useRef(null);
  const inputRef = useRef(null);

  // Live system clock (Apple-style clean date & time: 17 September 2026   •   10:35 PM)
  useEffect(() => {
    const updateTime = () => {
      const now = new Date();
      const day = now.getDate();
      const month = now.toLocaleDateString('en-US', { month: 'long' });
      const year = now.getFullYear();
      let hours = now.getHours();
      const minutes = String(now.getMinutes()).padStart(2, '0');
      const ampm = hours >= 12 ? 'PM' : 'AM';
      hours = hours % 12 || 12;
      const formattedTime = `${hours}:${minutes} ${ampm}`;
      setTimeString(`${day} ${month} ${year}   •   ${formattedTime}`);
    };
    updateTime();
    const interval = setInterval(updateTime, 1000);
    return () => clearInterval(interval);
  }, []);

  // Fetch product catalog for search if not passed
  useEffect(() => {
    if (products && products.length > 0) {
      setLocalProducts(products);
    } else {
      fetch('/api/products')
        .then((res) => res.json())
        .then((data) => {
          if (Array.isArray(data)) setLocalProducts(data);
        })
        .catch((err) => console.error('Error fetching products for search:', err));
    }
  }, [products]);

  // Click outside to close search dropdown
  useEffect(() => {
    const handleClickOutside = (e) => {
      if (searchWrapRef.current && !searchWrapRef.current.contains(e.target)) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // Construct comprehensive search items list
  const allSearchItems = [
    // 1. Navigation Pages
    {
      id: 'page-dashboard',
      title: 'Dashboard',
      category: 'Page',
      subtext: 'Overview, stability distribution & live KPIs',
      keywords: ['dashboard', 'home', 'kpi', 'console', 'overview'],
      action: () => onNavigate && onNavigate('dashboard'),
    },
    {
      id: 'page-products',
      title: 'Products Catalog',
      category: 'Page',
      subtext: 'PostgreSQL inventory, prices & sales records',
      keywords: ['products', 'catalog', 'inventory', 'stock', 'price', 'pricing'],
      action: () => onNavigate && onNavigate('products'),
    },
    {
      id: 'page-predictions',
      title: 'AI Inference Engine',
      category: 'Page',
      subtext: 'Multi-model XGBoost demand, risk & delay forecasts',
      keywords: ['predictions', 'ai', 'inference', 'forecast', 'xgboost', 'demand', 'delay', 'stockout'],
      action: () => onNavigate && onNavigate('predictions'),
    },
    {
      id: 'page-acapa',
      title: 'ACAPA Stability Analysis',
      category: 'Page',
      subtext: 'Geometric vector conflict angles & reliability scores',
      keywords: ['acapa', 'stability', 'divergence', 'vector', 'conflict', 'angle', 'geometry'],
      action: () => onNavigate && onNavigate('acapa'),
    },
    {
      id: 'page-stabilization',
      title: 'Transaction Stabilization',
      category: 'Page',
      subtext: 'Committed transaction stream & control authority',
      keywords: ['transaction', 'stabilization', 'authority', 'control', 'envelope', 'drift', 'stream'],
      action: () => onNavigate && onNavigate('stabilization'),
    },
    {
      id: 'page-feedback',
      title: 'Feedback Ledger',
      category: 'Page',
      subtext: 'Historical audit of prediction vs actual outcomes',
      keywords: ['feedback', 'ledger', 'audit', 'actuals', 'history', 'evaluation'],
      action: () => onNavigate && onNavigate('feedback'),
    },

    // 2. Useful Key Operational Concepts & Terms
    {
      id: 'term-demand',
      title: 'Demand Inferences & Scores',
      category: 'Metric',
      subtext: 'View current vs predicted demand in AI Inference',
      keywords: ['demand', 'score', 'predicted demand'],
      action: () => onNavigate && onNavigate('predictions'),
    },
    {
      id: 'term-inventory',
      title: 'Physical Inventory & Stock Levels',
      category: 'Metric',
      subtext: 'Inspect catalog stock in Products Catalog',
      keywords: ['inventory', 'units', 'stock', 'warehouse'],
      action: () => onNavigate && onNavigate('products'),
    },
    {
      id: 'term-stockout',
      title: 'Stockout Probability & Risk Gate',
      category: 'Safety',
      subtext: 'Evaluates stockout risk threshold (≥ 40%)',
      keywords: ['stockout', 'risk', 'probability', 'gate', 'critical'],
      action: () => onNavigate && onNavigate('predictions'),
    },
    {
      id: 'term-delay',
      title: 'Fulfillment & Delivery Delay',
      category: 'Metric',
      subtext: 'Delivery delay predictions in minutes',
      keywords: ['delay', 'delivery', 'fulfillment', 'minutes'],
      action: () => onNavigate && onNavigate('predictions'),
    },
    {
      id: 'term-stability',
      title: 'Stability Score & Bands',
      category: 'ACAPA Core',
      subtext: 'Safe / Caution / Unstable classification',
      keywords: ['stability', 'score', 'safe', 'caution', 'unstable', 'band'],
      action: () => onNavigate && onNavigate('acapa'),
    },
    {
      id: 'term-price',
      title: 'Pricing Authority & Policy',
      category: 'Control',
      subtext: 'Candidate price bounds & advisory policy',
      keywords: ['price', 'pricing', 'candidate', 'policy', 'hold', 'decrease', 'increase'],
      action: () => onNavigate && onNavigate('stabilization'),
    },
  ];

  // Dynamically add products from local state / database
  const productSearchItems = [];
  const catalog = localProducts.length > 0 ? localProducts : [
    { product_id: 1, product_name: 'Smartphone', current_price: 25000, inventory: 38 },
    { product_id: 2, product_name: 'Laptop', current_price: 60000, inventory: 15 },
    { product_id: 3, product_name: 'Headphones', current_price: 3500, inventory: 92 },
  ];

  catalog.forEach((p) => {
    const pId = p.product_id;
    const pName = p.product_name;
    const priceStr = `₹${Number(p.current_price || p.price || 0).toLocaleString('en-IN')}`;
    const invStr = `${p.inventory || 0}`;

    // 1. Direct Product Card Result
    productSearchItems.push({
      id: `prod-${pId}`,
      title: pName,
      category: 'Product',
      subtext: `${priceStr} • Inventory ${invStr}`,
      keywords: [pName.toLowerCase(), 'product', 'inventory', 'price'],
      action: () => onSelectProduct && onSelectProduct(pId),
    });

    // 2. Product Prediction Result
    productSearchItems.push({
      id: `prod-pred-${pId}`,
      title: `${pName} Prediction`,
      category: 'AI Inference',
      subtext: 'View predicted demand & stockout probability',
      keywords: [pName.toLowerCase(), 'prediction', 'demand', 'forecast', 'stockout'],
      action: () => {
        if (onNavigate) onNavigate('predictions');
        if (onSelectProduct) onSelectProduct(pId);
      },
    });

    // 3. Product Stability Result
    productSearchItems.push({
      id: `prod-stab-${pId}`,
      title: `${pName} Stability`,
      category: 'ACAPA Stability Analysis',
      subtext: 'View vector divergence & composite stability score',
      keywords: [pName.toLowerCase(), 'stability', 'divergence', 'angle', 'conflict'],
      action: () => {
        if (onNavigate) onNavigate('acapa');
        if (onSelectProduct) onSelectProduct(pId);
      },
    });
  });

  const combinedSearchItems = [...productSearchItems, ...allSearchItems];

  // Filter items according to search query
  const trimmedQuery = query.trim().toLowerCase();
  const filteredResults = trimmedQuery === ''
    ? []
    : combinedSearchItems.filter((item) => {
        const titleMatch = item.title.toLowerCase().includes(trimmedQuery);
        const catMatch = item.category.toLowerCase().includes(trimmedQuery);
        const subMatch = item.subtext.toLowerCase().includes(trimmedQuery);
        const keyMatch = item.keywords?.some((k) => k.toLowerCase().includes(trimmedQuery));
        return titleMatch || catMatch || subMatch || keyMatch;
      });

  const handleSelect = (item) => {
    if (item && item.action) {
      item.action();
    }
    setIsOpen(false);
    setQuery('');
  };

  const handleKeyDown = (e) => {
    if (!isOpen || filteredResults.length === 0) {
      if (e.key === 'ArrowDown' && filteredResults.length > 0) {
        setIsOpen(true);
        setSelectedIndex(0);
        e.preventDefault();
      }
      return;
    }

    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setSelectedIndex((prev) => (prev < filteredResults.length - 1 ? prev + 1 : 0));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setSelectedIndex((prev) => (prev > 0 ? prev - 1 : filteredResults.length - 1));
    } else if (e.key === 'Enter') {
      e.preventDefault();
      if (filteredResults[selectedIndex]) {
        handleSelect(filteredResults[selectedIndex]);
      }
    } else if (e.key === 'Escape') {
      e.preventDefault();
      setIsOpen(false);
      inputRef.current?.blur();
    }
  };

  const handleInputChange = (e) => {
    const val = e.target.value;
    setQuery(val);
    setSelectedIndex(0);
    setIsOpen(val.trim().length > 0);
  };

  return (
    <header className="top-bar">
      {/* 1. Global Search Input & Apple-Style Dropdown */}
      <div className="search-input-wrap" ref={searchWrapRef}>
        <Search size={15} />
        <input
          ref={inputRef}
          type="text"
          className="search-input"
          placeholder="Search products, metrics, logs..."
          value={query}
          onChange={handleInputChange}
          onFocus={() => query.trim().length > 0 && setIsOpen(true)}
          onKeyDown={handleKeyDown}
          title="Search products, pages, and operational metrics (↑/↓ to navigate, Enter to select, Esc to close)"
        />
        {query && (
          <button
            type="button"
            className="search-clear-btn"
            onClick={() => {
              setQuery('');
              setIsOpen(false);
              inputRef.current?.focus();
            }}
            title="Clear search"
          >
            <X size={13} />
          </button>
        )}

        {/* Apple-style Search Results Dropdown */}
        {isOpen && (
          <div className="search-dropdown-menu">
            {filteredResults.length > 0 ? (
              <div className="search-results-list">
                {filteredResults.map((item, index) => {
                  const isSelected = index === selectedIndex;
                  return (
                    <div
                      key={item.id}
                      className={`search-result-row ${isSelected ? 'selected' : ''}`}
                      onClick={() => handleSelect(item)}
                      onMouseEnter={() => setSelectedIndex(index)}
                    >
                      <div className="search-row-main">
                        <div className="search-row-title-wrap">
                          <span className="search-row-title">{item.title}</span>
                          <span className="search-row-category">{item.category}</span>
                        </div>
                        <div className="search-row-subtext">{item.subtext}</div>
                      </div>
                      <ArrowUpRight size={13} className="search-row-arrow" />
                    </div>
                  );
                })}
              </div>
            ) : (
              <div className="search-empty-state">
                No matching results for &ldquo;{query}&rdquo;
              </div>
            )}
          </div>
        )}
      </div>

      {/* 2. Right Top Actions - Clean System Controls */}
      <div className="top-actions">
        {/* System Status Indicator */}
        <div
          className="badge safe"
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '0.35rem',
            fontSize: '0.75rem',
            padding: '0.3rem 0.65rem',
          }}
          title="FastAPI & PostgreSQL connected"
        >
          <span className="dot safe" />
          <span>System Online</span>
        </div>

        {/* Live Clock / Status (Item 14: Clean sans-serif) */}
        <div className="top-time" title="Client system timestamp">
          {timeString}
        </div>

        {/* Refresh Button */}
        <button
          className="btn btn-secondary"
          onClick={onRefresh}
          disabled={loading}
          title="Fetch fresh data from FastAPI & PostgreSQL"
        >
          <RefreshCw size={14} className={loading ? 'spin' : ''} />
          <span>{loading ? 'Refreshing...' : 'Refresh'}</span>
        </button>
      </div>
    </header>
  );
}
