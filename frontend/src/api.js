/**
 * ACAPA Frontend API Service Layer
 * Centralized fetch utilities for ACAPA core and Module 18B Transactional Stabilization.
 */

const API_BASE = '/api';

/**
 * Handle API response errors consistently.
 */
async function handleResponse(res) {
  if (!res.ok) {
    let errorDetail = `HTTP ${res.status}: ${res.statusText}`;
    try {
      const data = await res.json();
      if (data && data.detail) {
        errorDetail = data.detail;
      }
    } catch {
      // Non-JSON error response
    }
    throw new Error(errorDetail);
  }
  return res.json();
}

/**
 * Health check
 */
export async function getHealth() {
  const res = await fetch(`${API_BASE}/health`, { cache: 'no-store' });
  return handleResponse(res);
}

/**
 * Dashboard summary
 */
export async function getDashboardSummary() {
  const res = await fetch(`${API_BASE}/dashboard/summary`, { cache: 'no-store' });
  return handleResponse(res);
}

/**
 * Products catalog
 */
export async function getProducts() {
  const res = await fetch(`${API_BASE}/products`, { cache: 'no-store' });
  return handleResponse(res);
}

/**
 * ML Predictions (Demand, Stockout, Delivery Delay)
 */
export async function getPredictions() {
  const res = await fetch(`${API_BASE}/predictions`, { cache: 'no-store' });
  return handleResponse(res);
}

/**
 * ACAPA Stability Analysis (Modules 1-6)
 */
export async function getAcapaAnalysis() {
  const res = await fetch(`${API_BASE}/acapa`, { cache: 'no-store' });
  return handleResponse(res);
}

export async function getAcapaProductDetail(productId) {
  const res = await fetch(`${API_BASE}/acapa/${productId}`, { cache: 'no-store' });
  return handleResponse(res);
}

/**
 * Feedback history
 */
export async function getFeedback(limit = 50) {
  const res = await fetch(`${API_BASE}/feedback?limit=${limit}`, { cache: 'no-store' });
  return handleResponse(res);
}

export async function submitFeedback(feedbackPayload) {
  const res = await fetch(`${API_BASE}/feedback`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(feedbackPayload),
  });
  return handleResponse(res);
}

/* ============================================================
   MODULE 18B — TRANSACTIONAL STABILIZATION API CLIENT
   ============================================================ */

/**
 * Fetch compact transactional stabilization summary for all products.
 */
export async function getStabilizationSummary() {
  const res = await fetch(`${API_BASE}/stabilization/summary`, { cache: 'no-store' });
  return handleResponse(res);
}

/**
 * Fetch complete transactional stabilization analysis for a single product.
 */
export async function getProductStabilization(productId, windowSeconds = 60) {
  const res = await fetch(
    `${API_BASE}/stabilization/${productId}?window_seconds=${windowSeconds}`,
    { cache: 'no-store' }
  );
  return handleResponse(res);
}

/**
 * Fetch recent committed database transition events and gradients for a product.
 */
export async function getProductEvents(productId, limit = 30) {
  const res = await fetch(
    `${API_BASE}/stabilization/${productId}/events?limit=${limit}`,
    { cache: 'no-store' }
  );
  return handleResponse(res);
}

/**
 * Run a read-only prototype control simulation.
 * Never updates PostgreSQL products.current_price.
 */
export async function simulateControlCandidate(productId, proposedPrice) {
  const res = await fetch(`${API_BASE}/stabilization/simulate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      product_id: parseInt(productId, 10),
      proposed_price: parseFloat(proposedPrice),
    }),
  });
  return handleResponse(res);
}
