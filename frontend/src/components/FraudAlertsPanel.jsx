import React from "react";
import { ShieldAlert } from "lucide-react";

export default function FraudAlertsPanel({ alerts = [], onUpdateStatus, onSelectTxId }) {
  return (
    <div className="card" style={{ marginBottom: 20 }}>
      <div className="card-header">
        <div>
          <h3 className="card-title">
            <ShieldAlert size={17} color="#f87171" /> Recent Fraud Alerts ({alerts.length})
          </h3>
          <p className="card-subtitle">
            Automatically triggered for CHALLENGED and BLOCKED transactions
          </p>
        </div>
      </div>

      {alerts.length === 0 ? (
        <div style={{ padding: "24px 12px", textAlign: "center", color: "#64748b", fontSize: "0.86rem" }}>
          No fraud alerts generated yet. High-risk transactions will appear here automatically.
        </div>
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Alert ID</th>
                <th>Transaction</th>
                <th>User / Method</th>
                <th>Amount</th>
                <th>Risk Score</th>
                <th>Decision</th>
                <th>Top Patterns</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {alerts.map((alert) => (
                <tr key={alert.alert_id} onClick={() => onSelectTxId(alert.transaction_id)}>
                  <td className="mono">{alert.alert_id}</td>
                  <td className="mono" style={{ color: "#93c5fd" }}>
                    {alert.transaction_id}
                  </td>
                  <td>
                    <div>{alert.user_id}</div>
                    <div style={{ fontSize: "0.73rem", color: "#94a3b8" }}>
                      {alert.payment_method} · {alert.location}
                    </div>
                  </td>
                  <td className="mono">
                    ₹{Number(alert.amount).toLocaleString("en-IN", { minimumFractionDigits: 2 })}
                  </td>
                  <td className="mono" style={{ fontWeight: 700 }}>
                    {alert.risk_score}/100
                  </td>
                  <td>
                    <span className={`decision-badge decision-${alert.decision}`}>
                      {alert.decision}
                    </span>
                  </td>
                  <td style={{ whiteSpace: "normal", minWidth: 200, fontSize: "0.77rem", color: "#cbd5e1" }}>
                    {alert.top_patterns.join(", ")}
                  </td>
                  <td onClick={(e) => e.stopPropagation()}>
                    <select
                      value={alert.status}
                      onChange={(e) => onUpdateStatus(alert.alert_id, e.target.value)}
                      style={{
                        background: "#141e33",
                        color: "#f1f5f9",
                        border: "1px solid rgba(148,163,184,0.28)",
                        borderRadius: 8,
                        padding: "5px 8px",
                        fontSize: "0.77rem",
                      }}
                    >
                      <option value="OPEN">OPEN</option>
                      <option value="REVIEWED">REVIEWED</option>
                      <option value="ESCALATED">ESCALATED</option>
                      <option value="DISMISSED">DISMISSED</option>
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
