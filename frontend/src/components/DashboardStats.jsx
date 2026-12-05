import React from "react";
import {
  Activity,
  CheckCircle2,
  AlertTriangle,
  OctagonX,
  BellRing,
} from "lucide-react";

export default function DashboardStats({ metrics }) {
  if (!metrics) return null;

  return (
    <div className="kpi-grid">
      <div className="kpi-card">
        <div className="kpi-label">
          <span>Total Analyzed</span>
          <Activity size={16} color="#60a5fa" />
        </div>
        <div className="kpi-value">{metrics.total_transactions}</div>
        <div className="kpi-foot">
          Total Volume: ₹{Number(metrics.total_volume).toLocaleString("en-IN")}
        </div>
      </div>

      <div className="kpi-card">
        <div className="kpi-label">
          <span>Approved</span>
          <CheckCircle2 size={16} color="#22c55e" />
        </div>
        <div className="kpi-value" style={{ color: "#4ade80" }}>
          {metrics.approved_count}
        </div>
        <div className="kpi-foot">{metrics.approval_rate}% approval rate</div>
      </div>

      <div className="kpi-card">
        <div className="kpi-label">
          <span>Challenged</span>
          <AlertTriangle size={16} color="#f97316" />
        </div>
        <div className="kpi-value" style={{ color: "#fb923c" }}>
          {metrics.challenged_count}
        </div>
        <div className="kpi-foot">{metrics.challenge_rate}% step-up rate</div>
      </div>

      <div className="kpi-card">
        <div className="kpi-label">
          <span>Blocked</span>
          <OctagonX size={16} color="#ef4444" />
        </div>
        <div className="kpi-value" style={{ color: "#f87171" }}>
          {metrics.blocked_count}
        </div>
        <div className="kpi-foot">
          Prevented: ₹{Number(metrics.blocked_volume).toLocaleString("en-IN")} (
          {metrics.block_rate}%)
        </div>
      </div>

      <div className="kpi-card">
        <div className="kpi-label">
          <span>Open Fraud Alerts</span>
          <BellRing size={16} color="#eab308" />
        </div>
        <div className="kpi-value" style={{ color: "#fde047" }}>
          {metrics.active_alerts_count}
        </div>
        <div className="kpi-foot">Avg Risk Score: {metrics.average_risk_score}/100</div>
      </div>
    </div>
  );
}
