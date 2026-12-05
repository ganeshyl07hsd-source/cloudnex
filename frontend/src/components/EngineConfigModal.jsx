import React, { useEffect, useState } from "react";
import { SlidersHorizontal, X, RotateCcw } from "lucide-react";

export default function EngineConfigModal({ open, config, onClose, onSave, onReset }) {
  const [draft, setDraft] = useState(config);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (config) setDraft(config);
    setError("");
  }, [config, open]);

  if (!open || !draft) return null;

  const setNum = (key, val) => {
    setDraft({ ...draft, [key]: Number(val) });
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setError("");
    setSaving(true);
    try {
      await onSave(draft);
      onClose();
    } catch (err) {
      setError(err.message || "Failed to update thresholds");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="card-header">
          <div>
            <h3 className="card-title">
              <SlidersHorizontal size={17} /> Fraud Engine Thresholds &amp; Weights
            </h3>
            <p className="card-subtitle">
              Configure automatic classification boundaries and rule sensitivity
            </p>
          </div>
          <button type="button" className="btn" onClick={onClose}>
            <X size={16} />
          </button>
        </div>

        <form className="form-stack" onSubmit={handleSave}>
          <div className="form-row-2">
            <div className="field">
              <label>APPROVE Max Score (0 – N)</label>
              <input
                type="number"
                min="0"
                max="98"
                value={draft.approve_max}
                onChange={(e) => setNum("approve_max", e.target.value)}
              />
            </div>
            <div className="field">
              <label>CHALLENGE Max Score (N+1 – M)</label>
              <input
                type="number"
                min="1"
                max="99"
                value={draft.challenge_max}
                onChange={(e) => setNum("challenge_max", e.target.value)}
              />
            </div>
          </div>

          <div className="form-row-2">
            <div className="field">
              <label>UPI High Amount (₹)</label>
              <input
                type="number"
                min="100"
                value={draft.upi_high_amount}
                onChange={(e) => setNum("upi_high_amount", e.target.value)}
              />
            </div>
            <div className="field">
              <label>UPI Very High Amount (₹)</label>
              <input
                type="number"
                min="100"
                value={draft.upi_very_high_amount}
                onChange={(e) => setNum("upi_very_high_amount", e.target.value)}
              />
            </div>
          </div>

          <div className="form-row-2">
            <div className="field">
              <label>Card High Amount (₹)</label>
              <input
                type="number"
                min="100"
                value={draft.card_high_amount}
                onChange={(e) => setNum("card_high_amount", e.target.value)}
              />
            </div>
            <div className="field">
              <label>Card Very High Amount (₹)</label>
              <input
                type="number"
                min="100"
                value={draft.card_very_high_amount}
                onChange={(e) => setNum("card_very_high_amount", e.target.value)}
              />
            </div>
          </div>

          <div className="form-row-2">
            <div className="field">
              <label>Rapid Burst Window (Minutes)</label>
              <input
                type="number"
                min="1"
                value={draft.rapid_burst_window_minutes}
                onChange={(e) => setNum("rapid_burst_window_minutes", e.target.value)}
              />
            </div>
            <div className="field">
              <label>Rapid Burst Txn Count</label>
              <input
                type="number"
                min="2"
                value={draft.rapid_burst_count}
                onChange={(e) => setNum("rapid_burst_count", e.target.value)}
              />
            </div>
          </div>

          <div className="form-row-2">
            <div className="field">
              <label>Location Switch Window (Minutes)</label>
              <input
                type="number"
                min="1"
                value={draft.geo_velocity_window_minutes}
                onChange={(e) => setNum("geo_velocity_window_minutes", e.target.value)}
              />
            </div>
            <div className="field">
              <label>Spending Spike Multiplier (x Avg)</label>
              <input
                type="number"
                step="0.1"
                min="1.2"
                value={draft.spending_spike_multiplier}
                onChange={(e) => setNum("spending_spike_multiplier", e.target.value)}
              />
            </div>
          </div>

          {error && <div className="error-banner">{error}</div>}

          <div style={{ display: "flex", justifyContent: "space-between", gap: 10, marginTop: 6 }}>
            <button type="button" className="btn" onClick={onReset} disabled={saving}>
              <RotateCcw size={14} /> Reset Defaults
            </button>
            <div style={{ display: "flex", gap: 8 }}>
              <button type="button" className="btn" onClick={onClose}>
                Cancel
              </button>
              <button type="submit" className="btn btn-primary" style={{ width: "auto" }} disabled={saving}>
                {saving ? "Saving..." : "Save Thresholds"}
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
}
