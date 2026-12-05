import React from "react";
import { BarChart3, PieChart } from "lucide-react";

const DECISION_COLOR = {
  APPROVE: "#22c55e",
  CHALLENGE: "#f97316",
  BLOCK: "#ef4444",
};

const LEVEL_COLOR = {
  LOW: "#22c55e",
  MEDIUM: "#eab308",
  HIGH: "#f97316",
  CRITICAL: "#ef4444",
};

export default function ActivityCharts({ metrics }) {
  if (!metrics) return null;

  const timeline = metrics.activity_timeline || [];
  const distribution = metrics.risk_distribution || [];
  const methods = metrics.payment_method_breakdown || [];
  const total = Math.max(metrics.total_transactions, 1);

  return (
    <div className="charts-grid">
      {/* Transaction Activity Timeline */}
      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">
              <BarChart3 size={17} /> Real-Time Transaction Activity &amp; Risk Trend
            </h3>
            <p className="card-subtitle">
              Chronological risk score trajectory across recent analyzed transactions
            </p>
          </div>
        </div>

        {timeline.length === 0 ? (
          <div style={{ padding: "48px 16px", textAlign: "center", color: "#64748b" }}>
            No transactions analyzed yet. Submit a transaction or run demo scenarios to view live
            activity.
          </div>
        ) : (
          <div>
            <svg viewBox="0 0 600 190" style={{ width: "100%", height: 210 }}>
              {/* Threshold guide lines */}
              <line
                x1="36"
                y1={155 - 0.7 * 130}
                x2="585"
                y2={155 - 0.7 * 130}
                stroke="rgba(239, 68, 68, 0.35)"
                strokeDasharray="4 4"
              />
              <line
                x1="36"
                y1={155 - 0.3 * 130}
                x2="585"
                y2={155 - 0.3 * 130}
                stroke="rgba(249, 115, 22, 0.35)"
                strokeDasharray="4 4"
              />
              <text x="6" y={159 - 0.7 * 130} fill="#f87171" fontSize="10">
                70
              </text>
              <text x="6" y={159 - 0.3 * 130} fill="#fb923c" fontSize="10">
                30
              </text>
              <text x="12" y="158" fill="#64748b" fontSize="10">
                0
              </text>

              {timeline.map((item, idx) => {
                const slotW = (585 - 42) / Math.max(timeline.length, 1);
                const barW = Math.min(28, Math.max(10, slotW * 0.62));
                const x = 42 + idx * slotW + (slotW - barW) / 2;
                const h = Math.max(4, (item.risk_score / 100) * 130);
                const y = 155 - h;
                const fill = DECISION_COLOR[item.decision] || "#3b82f6";

                return (
                  <g key={item.transaction_id}>
                    <title>
                      {`${item.transaction_id}: Risk ${item.risk_score}/100 (${item.decision}) · ₹${item.amount}`}
                    </title>
                    <rect x={x} y={y} width={barW} height={h} rx="4" fill={fill} opacity="0.88" />
                    <text
                      x={x + barW / 2}
                      y={y - 5}
                      textAnchor="middle"
                      fill="#cbd5e1"
                      fontSize="9"
                      fontFamily="JetBrains Mono, monospace"
                    >
                      {item.risk_score}
                    </text>
                    <text
                      x={x + barW / 2}
                      y="174"
                      textAnchor="middle"
                      fill="#64748b"
                      fontSize="8.5"
                      fontFamily="JetBrains Mono, monospace"
                    >
                      {item.label}
                    </text>
                  </g>
                );
              })}
            </svg>
            <div style={{ display: "flex", gap: 16, fontSize: "0.75rem", color: "#94a3b8" }}>
              <span style={{ display: "inline-flex", alignItems: "center", gap: 5 }}>
                <span style={{ width: 10, height: 10, borderRadius: 2, background: "#22c55e" }} />
                Approve
              </span>
              <span style={{ display: "inline-flex", alignItems: "center", gap: 5 }}>
                <span style={{ width: 10, height: 10, borderRadius: 2, background: "#f97316" }} />
                Challenge
              </span>
              <span style={{ display: "inline-flex", alignItems: "center", gap: 5 }}>
                <span style={{ width: 10, height: 10, borderRadius: 2, background: "#ef4444" }} />
                Block
              </span>
            </div>
          </div>
        )}
      </div>

      {/* Risk Distribution & Payment Breakdown */}
      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">
              <PieChart size={17} /> Risk Distribution &amp; Channel Split
            </h3>
            <p className="card-subtitle">Live breakdown derived from persisted transactions</p>
          </div>
        </div>

        <div>
          {distribution.map((bucket) => {
            const pct = metrics.total_transactions
              ? Math.round((bucket.count / total) * 100)
              : 0;
            return (
              <div key={bucket.bucket} className="bar-row">
                <div className="bar-row-head">
                  <span>{bucket.bucket}</span>
                  <span className="mono" style={{ color: "#cbd5e1" }}>
                    {bucket.count} ({pct}%)
                  </span>
                </div>
                <div className="bar-track">
                  <div
                    className="bar-fill"
                    style={{
                      width: `${pct}%`,
                      backgroundColor: LEVEL_COLOR[bucket.level] || "#3b82f6",
                    }}
                  />
                </div>
              </div>
            );
          })}
        </div>

        <div
          style={{
            marginTop: 18,
            paddingTop: 14,
            borderTop: "1px solid rgba(148, 163, 184, 0.14)",
            display: "grid",
            gridTemplateColumns: "1fr 1fr",
            gap: 10,
          }}
        >
          {methods.map((m) => (
            <div key={m.method} className="meta-item">
              <span>{m.method} Channel</span>
              <strong>{m.count} txns</strong>
              <div style={{ fontSize: "0.73rem", color: "#94a3b8", marginTop: 3 }}>
                ₹{Number(m.volume).toLocaleString("en-IN")} · {m.flagged} flagged
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
