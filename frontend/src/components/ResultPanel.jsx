import React, { useEffect, useState } from "react";
import {
  CheckCircle2,
  AlertTriangle,
  OctagonX,
  ShieldCheck,
  KeyRound,
  Activity,
} from "lucide-react";
import RiskGauge from "./RiskGauge";

function DecisionIcon({ decision }) {
  if (decision === "APPROVE") return <CheckCircle2 size={18} />;
  if (decision === "CHALLENGE") return <AlertTriangle size={18} />;
  return <OctagonX size={18} />;
}

export default function ResultPanel({ result, thresholds }) {
  const [simStepUpStatus, setSimStepUpStatus] = useState(null);

  useEffect(() => {
    setSimStepUpStatus(null);
  }, [result?.transaction_id]);

  if (!result) {
    return (
      <div className="card" style={{ minHeight: 460, display: "grid", placeItems: "center" }}>
        <div style={{ textAlign: "center", maxWidth: 420, padding: 20 }}>
          <div
            style={{
              width: 56,
              height: 56,
              borderRadius: 16,
              margin: "0 auto 14px",
              display: "grid",
              placeItems: "center",
              background: "rgba(59, 130, 246, 0.14)",
              color: "#60a5fa",
            }}
          >
            <ShieldCheck size={28} />
          </div>
          <h3 style={{ margin: "0 0 8px" }}>Ready for Real-Time Analysis</h3>
          <p style={{ margin: 0, fontSize: "0.86rem", color: "#94a3b8", lineHeight: 1.5 }}>
            Submit a UPI or Card transaction on the left—or click one of the 5 test scenarios
            below—to inspect live risk scoring, triggered fraud rules, and automated decisioning.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="card">
      <div className="card-header">
        <div>
          <h2 className="card-title">
            <Activity size={18} /> Automated Fraud Evaluation Result
          </h2>
          <p className="card-subtitle">
            Evaluated independently by backend rule &amp; behavioral engine
          </p>
        </div>
        <span className={`decision-badge decision-${result.decision}`}>
          <DecisionIcon decision={result.decision} />
          {result.decision}
        </span>
      </div>

      <div className={`result-hero border-${result.decision}`}>
        <RiskGauge score={result.risk_score} thresholds={thresholds} />

        <div className="meta-grid">
          <div className="meta-item">
            <span>Transaction ID</span>
            <strong className="mono">{result.transaction_id}</strong>
          </div>
          <div className="meta-item">
            <span>Transaction Amount</span>
            <strong>₹{Number(result.amount).toLocaleString("en-IN", { minimumFractionDigits: 2 })}</strong>
          </div>
          <div className="meta-item">
            <span>Final Decision</span>
            <strong
              style={{
                color:
                  result.decision === "APPROVE"
                    ? "#4ade80"
                    : result.decision === "CHALLENGE"
                    ? "#fb923c"
                    : "#f87171",
              }}
            >
              {result.decision}
            </strong>
          </div>
          <div className="meta-item">
            <span>Risk Level</span>
            <strong>{result.risk_level}</strong>
          </div>
          <div className="meta-item">
            <span>Payment / Merchant</span>
            <strong>
              {result.payment_method} · {result.merchant_id}
            </strong>
          </div>
          <div className="meta-item">
            <span>Timestamp of Analysis</span>
            <strong>{new Date(result.analyzed_at).toLocaleString()}</strong>
          </div>
        </div>
      </div>

      {result.decision === "CHALLENGE" && result.verification && (
        <div className="challenge-box">
          <h4>
            <KeyRound size={16} /> Step-Up Verification Required:{" "}
            {result.verification.challenge_type}
          </h4>
          <p>{result.verification.instructions}</p>
          <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 10 }}>
            <span className="mono" style={{ fontSize: "0.78rem", color: "#fed7aa" }}>
              Challenge Token: {result.verification.verification_code_hint}
            </span>
            {simStepUpStatus === "verified" ? (
              <span className="decision-badge decision-APPROVE">
                Simulated OTP / Biometric Passed
              </span>
            ) : (
              <button
                type="button"
                className="btn"
                style={{ padding: "6px 12px", fontSize: "0.78rem" }}
                onClick={() => setSimStepUpStatus("verified")}
              >
                Simulate Customer Verification
              </button>
            )}
          </div>
        </div>
      )}

      <div style={{ marginBottom: 16 }}>
        <h4 style={{ margin: "0 0 8px", fontSize: "0.86rem", color: "#cbd5e1" }}>
          Decision Explanation
        </h4>
        <div
          style={{
            padding: "12px 14px",
            borderRadius: 10,
            background: "rgba(15, 23, 42, 0.7)",
            border: "1px solid rgba(148, 163, 184, 0.14)",
            fontSize: "0.86rem",
            lineHeight: 1.55,
            color: "#e2e8f0",
          }}
        >
          {result.explanation}
        </div>
      </div>

      <div style={{ marginBottom: 16 }}>
        <h4 style={{ margin: "0 0 8px", fontSize: "0.86rem", color: "#cbd5e1" }}>
          Detected Suspicious Patterns ({result.detected_patterns.length})
        </h4>
        {result.detected_patterns.length === 0 ? (
          <div
            style={{
              padding: "10px 14px",
              borderRadius: 10,
              background: "rgba(34, 197, 94, 0.08)",
              border: "1px solid rgba(34, 197, 94, 0.25)",
              color: "#86efac",
              fontSize: "0.83rem",
            }}
          >
            No suspicious behavioral, velocity, location, merchant, or device anomalies detected.
          </div>
        ) : (
          <>
            <div className="pattern-pills">
              {result.detected_patterns.map((pattern) => (
                <span key={pattern} className="pattern-pill">
                  {pattern}
                </span>
              ))}
            </div>
            <div className="rule-list">
              {result.triggered_rules.map((rule) => (
                <div key={rule.code} className="rule-card">
                  <div className="rule-card-top">
                    <strong style={{ fontSize: "0.86rem" }}>
                      {rule.name}{" "}
                      <span style={{ color: "#94a3b8", fontWeight: 500 }}>
                        ({rule.category})
                      </span>
                    </strong>
                    <span className="rule-points">+{rule.points} pts</span>
                  </div>
                  <div style={{ fontSize: "0.82rem", color: "#cbd5e1", marginBottom: 4 }}>
                    {rule.description}
                  </div>
                  <div className="mono" style={{ fontSize: "0.74rem", color: "#94a3b8" }}>
                    Evidence: {rule.evidence}
                  </div>
                </div>
              ))}
            </div>
          </>
        )}
      </div>

      {result.historical_context && (
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            gap: 14,
            paddingTop: 12,
            borderTop: "1px solid rgba(148, 163, 184, 0.14)",
            fontSize: "0.78rem",
            color: "#94a3b8",
          }}
        >
          <span>
            User Prior Txns:{" "}
            <strong style={{ color: "#e2e8f0" }}>
              {result.historical_context.user_prior_transactions}
            </strong>
          </span>
          <span>
            User Baseline Avg:{" "}
            <strong style={{ color: "#e2e8f0" }}>
              {result.historical_context.user_average_amount != null
                ? `₹${Number(result.historical_context.user_average_amount).toLocaleString("en-IN")}`
                : "New user"}
            </strong>
          </span>
          <span>
            Prior Blocks / Challenges:{" "}
            <strong style={{ color: "#e2e8f0" }}>
              {result.historical_context.user_prior_blocks} /{" "}
              {result.historical_context.user_prior_challenges}
            </strong>
          </span>
        </div>
      )}
    </div>
  );
}
