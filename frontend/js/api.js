/**
 * API Client — Handles all backend communication.
 */
const API_BASE = window.location.origin;

const api = {
  /**
   * Run RCA analysis.
   */
  async analyze(data) {
    const response = await fetch(`${API_BASE}/api/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    if (!response.ok) {
      const err = await response.json().catch(() => ({}));
      throw new Error(err.detail || `Analysis failed (${response.status})`);
    }
    return response.json();
  },

  /**
   * Get demo scenarios.
   */
  async getDemoScenarios() {
    const response = await fetch(`${API_BASE}/api/demo-scenarios`);
    if (!response.ok) throw new Error('Failed to load demo scenarios');
    return response.json();
  },

  /**
   * Get past incidents.
   */
  async getIncidents() {
    const response = await fetch(`${API_BASE}/api/incidents`);
    if (!response.ok) throw new Error('Failed to load incidents');
    return response.json();
  },

  /**
   * Health check.
   */
  async healthCheck() {
    try {
      const response = await fetch(`${API_BASE}/api/health`);
      return response.ok;
    } catch {
      return false;
    }
  }
};

window.api = api;
