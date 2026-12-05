import React from "react";
import { Play, FlaskConical } from "lucide-react";

export default function SampleScenarios({
  scenarios,
  onPrefillScenario,
  onRunScenarioSequence,
  onRunAllDemo,
  loading,
}) {
  return (
    <div className="card" style={{ marginTop: 20 }}>
      <div className="card-header">
        <div>
          <h3 className="card-title">
            <FlaskConical size={17} /> Test Scenarios (Simulated Input Presets)
          </h3>
          <p className="card-subtitle">
            Scenarios supply raw transaction inputs only—click to prefill the form or execute the
            multi-step sequence live against the fraud engine.
          </p>
        </div>
        <button
          type="button"
          className="btn"
          onClick={onRunAllDemo}
          disabled={loading}
          style={{ borderColor: "rgba(59, 130, 246, 0.45)", color: "#93c5fd" }}
        >
          <Play size={14} /> Run All 5 Scenarios
        </button>
      </div>

      <div className="scenarios-grid">
        {scenarios.map((scenario) => {
          const isSequence = scenario.transactions.length > 1;
          return (
            <div key={scenario.id} className="scenario-btn" style={{ cursor: "default" }}>
              <strong>{scenario.title}</strong>
              <span style={{ marginBottom: 10 }}>{scenario.description}</span>
              <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                <button
                  type="button"
                  className="btn"
                  style={{ padding: "5px 10px", fontSize: "0.74rem" }}
                  onClick={() => onPrefillScenario(scenario)}
                  disabled={loading}
                >
                  Prefill Form
                </button>
                <button
                  type="button"
                  className="btn"
                  style={{
                    padding: "5px 10px",
                    fontSize: "0.74rem",
                    borderColor: "rgba(6, 182, 212, 0.4)",
                    color: "#67e8f9",
                  }}
                  onClick={() => onRunScenarioSequence(scenario)}
                  disabled={loading}
                >
                  <Play size={12} />{" "}
                  {isSequence
                    ? `Execute ${scenario.transactions.length} Steps`
                    : "Analyze Now"}
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
