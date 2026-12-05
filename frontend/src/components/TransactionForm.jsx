import React from "react";
import { RefreshCw, ShieldAlert, CreditCard, Smartphone, Clock } from "lucide-react";

const SAMPLE_LOCATIONS = [
  "Bengaluru, IN",
  "Mumbai, IN",
  "New Delhi, IN",
  "Hyderabad, IN",
  "Pune, IN",
  "Chennai, IN",
  "Kolkata, IN",
  "London, UK",
  "Singapore, SG",
  "Dubai, AE",
];

export default function TransactionForm({
  form,
  onChange,
  onRegenerateId,
  onSubmit,
  loading,
  error,
}) {
  const handleField = (key, value) => {
    onChange({ ...form, [key]: value });
  };

  const handleFormSubmit = (e) => {
    e.preventDefault();
    onSubmit();
  };

  return (
    <div className="card">
      <div className="card-header">
        <div>
          <h2 className="card-title">Real-Time Transaction Input</h2>
          <p className="card-subtitle">
            Enter transaction attributes only. Risk scoring and decisions are computed automatically.
          </p>
        </div>
      </div>

      <form className="form-stack" onSubmit={handleFormSubmit}>
        <div className="field">
          <label htmlFor="tx-id">
            <span>1. Transaction ID (Auto-Generated)</span>
          </label>
          <div className="input-with-btn">
            <input
              id="tx-id"
              className="mono"
              type="text"
              value={form.transaction_id}
              readOnly
            />
            <button
              type="button"
              className="btn"
              onClick={onRegenerateId}
              title="Generate new Transaction ID"
            >
              <RefreshCw size={15} />
            </button>
          </div>
        </div>

        <div className="form-row-2">
          <div className="field">
            <label htmlFor="user-id">2. User ID</label>
            <input
              id="user-id"
              type="text"
              required
              minLength={2}
              placeholder="e.g. USR-1001"
              value={form.user_id}
              onChange={(e) => handleField("user_id", e.target.value)}
            />
          </div>

          <div className="field">
            <label>3. Payment Method</label>
            <div className="method-toggle">
              <button
                type="button"
                className={`method-option ${form.payment_method === "UPI" ? "selected" : ""}`}
                onClick={() => handleField("payment_method", "UPI")}
              >
                <Smartphone size={15} /> UPI
              </button>
              <button
                type="button"
                className={`method-option ${form.payment_method === "Card" ? "selected" : ""}`}
                onClick={() => handleField("payment_method", "Card")}
              >
                <CreditCard size={15} /> Card
              </button>
            </div>
          </div>
        </div>

        <div className="form-row-2">
          <div className="field">
            <label htmlFor="amount">4. Transaction Amount (₹ INR)</label>
            <input
              id="amount"
              type="number"
              step="0.01"
              min="1"
              max="10000000"
              required
              placeholder="e.g. 1250"
              value={form.amount}
              onChange={(e) => handleField("amount", e.target.value)}
            />
          </div>

          <div className="field">
            <label htmlFor="location">5. Transaction Location</label>
            <input
              id="location"
              list="location-suggestions"
              type="text"
              required
              minLength={2}
              placeholder="e.g. Bengaluru, IN"
              value={form.location}
              onChange={(e) => handleField("location", e.target.value)}
            />
            <datalist id="location-suggestions">
              {SAMPLE_LOCATIONS.map((loc) => (
                <option key={loc} value={loc} />
              ))}
            </datalist>
          </div>
        </div>

        <div className="form-row-2">
          <div className="field">
            <label htmlFor="merchant-id">6. Merchant ID</label>
            <input
              id="merchant-id"
              type="text"
              required
              minLength={2}
              placeholder="e.g. MERCH-GROCERY-01"
              value={form.merchant_id}
              onChange={(e) => handleField("merchant_id", e.target.value)}
            />
          </div>

          <div className="field">
            <label htmlFor="device-id">7. Device ID</label>
            <input
              id="device-id"
              type="text"
              required
              minLength={2}
              placeholder="e.g. DEV-PIXEL-1001"
              value={form.device_id}
              onChange={(e) => handleField("device_id", e.target.value)}
            />
          </div>
        </div>

        <div className="field">
          <label htmlFor="tx-timestamp">
            <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
              <Clock size={13} /> 8. Transaction Date &amp; Time
            </span>
            <span className="checkbox-inline">
              <input
                type="checkbox"
                checked={form.useCustomTimestamp}
                onChange={(e) => handleField("useCustomTimestamp", e.target.checked)}
              />
              Override for testing
            </span>
          </label>
          {form.useCustomTimestamp ? (
            <input
              id="tx-timestamp"
              type="datetime-local"
              required
              value={form.customTimestamp}
              onChange={(e) => handleField("customTimestamp", e.target.value)}
            />
          ) : (
            <input
              id="tx-timestamp"
              type="text"
              readOnly
              value={`Auto (Current Time): ${new Date().toLocaleString()}`}
            />
          )}
        </div>

        <div className="security-note">
          <ShieldAlert size={16} style={{ flexShrink: 0, marginTop: 1 }} />
          <span>
            Simulated payment metadata only. Never enter real card numbers, CVVs, PINs, or banking
            passwords.
          </span>
        </div>

        {error && <div className="error-banner">{error}</div>}

        <button type="submit" className="btn btn-primary" disabled={loading}>
          {loading ? "ANALYZING TRANSACTION..." : "ANALYZE TRANSACTION"}
        </button>
      </form>
    </div>
  );
}
