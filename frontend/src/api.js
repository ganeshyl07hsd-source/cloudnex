const API_BASE = import.meta.env.VITE_API_BASE || "";

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const errData = await res.json();
      if (typeof errData.detail === "string") {
        message = errData.detail;
      } else if (Array.isArray(errData.detail)) {
        message = errData.detail
          .map((e) => `${e.loc?.slice(-1)[0] || "field"}: ${e.msg}`)
          .join("; ");
      }
    } catch {
      // ignore non-JSON error body
    }
    throw new Error(message);
  }
  return res.json();
}

export const api = {
  health: () => request("/api/health"),
  analyzeTransaction: (payload) =>
    request("/api/transactions/analyze", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  listTransactions: (params = {}) => {
    const qs = new URLSearchParams();
    if (params.decision) qs.set("decision", params.decision);
    if (params.payment_method) qs.set("payment_method", params.payment_method);
    if (params.search) qs.set("search", params.search);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return request(`/api/transactions${suffix}`);
  },
  getDashboard: () => request("/api/dashboard"),
  listAlerts: () => request("/api/alerts"),
  updateAlertStatus: (alertId, status) =>
    request(`/api/alerts/${encodeURIComponent(alertId)}`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    }),
  getConfig: () => request("/api/config"),
  updateConfig: (cfg) =>
    request("/api/config", {
      method: "PUT",
      body: JSON.stringify(cfg),
    }),
  resetConfig: () => request("/api/config/reset", { method: "POST" }),
  getScenarios: () => request("/api/scenarios"),
  runDemoScenarios: () => request("/api/scenarios/run-demo", { method: "POST" }),
  resetAllData: () => request("/api/data/reset", { method: "DELETE" }),
  exportReport: (format = "csv") =>
    request(`/api/reports/export?format=${encodeURIComponent(format)}`, {
      method: "POST",
    }),
};
