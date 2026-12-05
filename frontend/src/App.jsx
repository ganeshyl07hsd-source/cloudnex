import React, { useCallback, useEffect, useState } from "react";
import {
  Shield,
  LayoutDashboard,
  ScanSearch,
  History,
  SlidersHorizontal,
  Trash2,
} from "lucide-react";
import { api } from "./api";
import TransactionForm from "./components/TransactionForm";
import ResultPanel from "./components/ResultPanel";
import SampleScenarios from "./components/SampleScenarios";
import DashboardStats from "./components/DashboardStats";
import ActivityCharts from "./components/ActivityCharts";
import FraudAlertsPanel from "./components/FraudAlertsPanel";
import TransactionHistory from "./components/TransactionHistory";
import EngineConfigModal from "./components/EngineConfigModal";

function generateClientTxId() {
  const now = new Date();
  const stamp = now
    .toISOString()
    .replace(/[-:T.Z]/g, "")
    .slice(0, 14);
  const rand = Math.random().toString(16).slice(2, 8).toUpperCase();
  return `TXN-${stamp}-${rand}`;
}

function toLocalDateTimeInput(isoStr) {
  const dt = isoStr ? new Date(isoStr) : new Date();
  const offset = dt.getTimezoneOffset() * 60000;
  return new Date(dt.getTime() - offset).toISOString().slice(0, 16);
}

const INITIAL_FORM = () => ({
  transaction_id: generateClientTxId(),
  user_id: "",
  payment_method: "UPI",
  amount: "",
  location: "",
  merchant_id: "",
  device_id: "",
  useCustomTimestamp: false,
  customTimestamp: toLocalDateTimeInput(),
});

export default function App() {
  const [activeTab, setActiveTab] = useState("analyze");
  const [form, setForm] = useState(INITIAL_FORM);
  const [result, setResult] = useState(null);
  const [transactions, setTransactions] = useState([]);
  const [dashboard, setDashboard] = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [scenarios, setScenarios] = useState([]);
  const [config, setConfig] = useState(null);
  const [health, setHealth] = useState(null);

  const [loading, setLoading] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [lastExport, setLastExport] = useState(null);
  const [error, setError] = useState("");
  const [configOpen, setConfigOpen] = useState(false);

  const refreshAll = useCallback(async () => {
    try {
      const [txList, dashData, alertList] = await Promise.all([
        api.listTransactions(),
        api.getDashboard(),
        api.listAlerts(),
      ]);
      setTransactions(txList);
      setDashboard(dashData);
      setAlerts(alertList);
    } catch (err) {
      setError(err.message || "Unable to connect to FraudGuard backend.");
    }
  }, []);

  useEffect(() => {
    Promise.all([
      api.health().then(setHealth).catch(() => null),
      api.getConfig().then(setConfig).catch(() => null),
      api.getScenarios().then(setScenarios).catch(() => []),
      refreshAll(),
    ]);
  }, [refreshAll]);

  const handleAnalyzeSubmit = async () => {
    setError("");
    const parsedAmount = Number(form.amount);
    if (!Number.isFinite(parsedAmount) || parsedAmount <= 0) {
      setError("Please enter a valid positive transaction amount.");
      return;
    }

    setLoading(true);
    try {
      const payload = {
        transaction_id: form.transaction_id,
        user_id: form.user_id.trim(),
        payment_method: form.payment_method,
        amount: parsedAmount,
        location: form.location.trim(),
        merchant_id: form.merchant_id.trim(),
        device_id: form.device_id.trim(),
      };
      if (form.useCustomTimestamp && form.customTimestamp) {
        payload.timestamp = new Date(form.customTimestamp).toISOString();
      }

      const analysis = await api.analyzeTransaction(payload);
      setResult(analysis);
      setForm((prev) => ({
        ...prev,
        transaction_id: generateClientTxId(),
      }));
      await refreshAll();
    } catch (err) {
      setError(err.message || "Transaction analysis failed.");
    } finally {
      setLoading(false);
    }
  };

  const handlePrefillScenario = (scenario) => {
    const sample = scenario.transactions[scenario.transactions.length - 1];
    if (!sample) return;
    setError("");
    setForm({
      transaction_id: generateClientTxId(),
      user_id: sample.user_id,
      payment_method: sample.payment_method,
      amount: String(sample.amount),
      location: sample.location,
      merchant_id: sample.merchant_id,
      device_id: sample.device_id,
      useCustomTimestamp: Boolean(sample.timestamp),
      customTimestamp: toLocalDateTimeInput(sample.timestamp),
    });
  };

  const handleRunScenarioSequence = async (scenario) => {
    setError("");
    setLoading(true);
    try {
      let latest = null;
      // Refresh scenario timestamps cleanly right before executing
      const freshScenarios = await api.getScenarios();
      const matched = freshScenarios.find((s) => s.id === scenario.id) || scenario;

      for (const tx of matched.transactions) {
        latest = await api.analyzeTransaction({
          ...tx,
          transaction_id: generateClientTxId(),
        });
      }
      if (latest) setResult(latest);
      await refreshAll();
    } catch (err) {
      setError(err.message || "Failed to execute scenario.");
    } finally {
      setLoading(false);
    }
  };

  const handleRunAllDemo = async () => {
    setError("");
    setLoading(true);
    try {
      const results = await api.runDemoScenarios();
      if (results.length > 0) {
        setResult(results[results.length - 1]);
      }
      await refreshAll();
    } catch (err) {
      setError(err.message || "Failed to run demo suite.");
    } finally {
      setLoading(false);
    }
  };

  const handleUpdateAlertStatus = async (alertId, status) => {
    try {
      await api.updateAlertStatus(alertId, status);
      await refreshAll();
    } catch (err) {
      setError(err.message || "Failed to update alert status.");
    }
  };

  const handleInspectTxById = (txId) => {
    const found = transactions.find((t) => t.transaction_id === txId);
    if (found) {
      setResult(found);
      setActiveTab("analyze");
    }
  };

  const handleSelectTransaction = (tx) => {
    setResult(tx);
    setActiveTab("analyze");
  };

  const handleExportReport = async (format) => {
    setExporting(true);
    setError("");
    try {
      const resp = await api.exportReport(format);
      setLastExport(resp);
    } catch (err) {
      setError(err.message || "Report export failed.");
    } finally {
      setExporting(false);
    }
  };

  const handleResetData = async () => {
    setLoading(true);
    setError("");
    try {
      await api.resetAllData();
      setResult(null);
      setLastExport(null);
      await refreshAll();
    } catch (err) {
      setError(err.message || "Failed to reset data.");
    } finally {
      setLoading(false);
    }
  };

  const handleSaveConfig = async (newCfg) => {
    const updated = await api.updateConfig(newCfg);
    setConfig(updated);
  };

  const handleResetConfig = async () => {
    const reset = await api.resetConfig();
    setConfig(reset);
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-icon">
            <Shield size={24} />
          </div>
          <div>
            <h1>FRAUDGUARD AI</h1>
            <p>Real-Time UPI &amp; Card Fraud Detection Engine</p>
          </div>
        </div>

        <div className="topbar-actions">
          <div className="status-pill">
            <span className="dot-live" />
            <span>
              Engine Online · Storage:{" "}
              <strong className="mono" style={{ color: "#e2e8f0" }}>
                {health?.storage_backend || dashboard?.storage_backend || "sqlite"}
              </strong>
            </span>
          </div>

          <button type="button" className="btn" onClick={() => setConfigOpen(true)}>
            <SlidersHorizontal size={15} /> Engine Thresholds
          </button>

          <button
            type="button"
            className="btn btn-danger"
            onClick={handleResetData}
            disabled={loading}
          >
            <Trash2 size={15} /> Clear History
          </button>
        </div>
      </header>

      <nav className="tab-bar">
        <button
          type="button"
          className={`tab-btn ${activeTab === "analyze" ? "active" : ""}`}
          onClick={() => setActiveTab("analyze")}
        >
          <ScanSearch size={16} /> Analyze Transaction
        </button>

        <button
          type="button"
          className={`tab-btn ${activeTab === "dashboard" ? "active" : ""}`}
          onClick={() => setActiveTab("dashboard")}
        >
          <LayoutDashboard size={16} /> Admin Dashboard
          {dashboard?.active_alerts_count > 0 && (
            <span className="badge-count">{dashboard.active_alerts_count}</span>
          )}
        </button>

        <button
          type="button"
          className={`tab-btn ${activeTab === "history" ? "active" : ""}`}
          onClick={() => setActiveTab("history")}
        >
          <History size={16} /> Transaction History ({transactions.length})
        </button>
      </nav>

      {activeTab === "analyze" && (
        <>
          <div className="analyzer-grid">
            <TransactionForm
              form={form}
              onChange={setForm}
              onRegenerateId={() =>
                setForm((prev) => ({ ...prev, transaction_id: generateClientTxId() }))
              }
              onSubmit={handleAnalyzeSubmit}
              loading={loading}
              error={error}
            />
            <ResultPanel result={result} thresholds={config} />
          </div>

          <SampleScenarios
            scenarios={scenarios}
            onPrefillScenario={handlePrefillScenario}
            onRunScenarioSequence={handleRunScenarioSequence}
            onRunAllDemo={handleRunAllDemo}
            loading={loading}
          />

          <div style={{ marginTop: 20 }}>
            <TransactionHistory
              transactions={transactions.slice(0, 12)}
              onSelectTransaction={handleSelectTransaction}
              onExportReport={handleExportReport}
              exporting={exporting}
              lastExport={lastExport}
            />
          </div>
        </>
      )}

      {activeTab === "dashboard" && (
        <>
          <DashboardStats metrics={dashboard} />
          <ActivityCharts metrics={dashboard} />
          <FraudAlertsPanel
            alerts={alerts}
            onUpdateStatus={handleUpdateAlertStatus}
            onSelectTxId={handleInspectTxById}
          />
        </>
      )}

      {activeTab === "history" && (
        <TransactionHistory
          transactions={transactions}
          onSelectTransaction={handleSelectTransaction}
          onExportReport={handleExportReport}
          exporting={exporting}
          lastExport={lastExport}
        />
      )}

      <EngineConfigModal
        open={configOpen}
        config={config}
        onClose={() => setConfigOpen(false)}
        onSave={handleSaveConfig}
        onReset={handleResetConfig}
      />
    </div>
  );
}
