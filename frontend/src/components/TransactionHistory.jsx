import React, { useMemo, useState } from "react";
import { Download, History, Search } from "lucide-react";

export default function TransactionHistory({
  transactions = [],
  onSelectTransaction,
  onExportReport,
  exporting,
  lastExport,
}) {
  const [search, setSearch] = useState("");
  const [decisionFilter, setDecisionFilter] = useState("ALL");
  const [methodFilter, setMethodFilter] = useState("ALL");

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return transactions.filter((tx) => {
      if (decisionFilter !== "ALL" && tx.decision !== decisionFilter) return false;
      if (methodFilter !== "ALL" && tx.payment_method !== methodFilter) return false;
      if (!q) return true;
      return (
        tx.transaction_id.toLowerCase().includes(q) ||
        tx.user_id.toLowerCase().includes(q) ||
        tx.location.toLowerCase().includes(q) ||
        tx.merchant_id.toLowerCase().includes(q) ||
        tx.device_id.toLowerCase().includes(q)
      );
    });
  }, [transactions, search, decisionFilter, methodFilter]);

  return (
    <div className="card">
      <div className="card-header">
        <div>
          <h3 className="card-title">
            <History size={17} /> Automatic Transaction History ({filtered.length})
          </h3>
          <p className="card-subtitle">
            Every analyzed transaction is saved automatically. Click any row to inspect full rule
            diagnostics.
          </p>
        </div>

        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          <button
            type="button"
            className="btn"
            disabled={exporting || transactions.length === 0}
            onClick={() => onExportReport("csv")}
          >
            <Download size={14} /> Export CSV
          </button>
          <button
            type="button"
            className="btn"
            disabled={exporting || transactions.length === 0}
            onClick={() => onExportReport("json")}
          >
            <Download size={14} /> Export JSON
          </button>
        </div>
      </div>

      {lastExport && (
        <div
          style={{
            marginBottom: 14,
            padding: "10px 14px",
            borderRadius: 10,
            background: "rgba(34, 197, 94, 0.1)",
            border: "1px solid rgba(34, 197, 94, 0.3)",
            fontSize: "0.8rem",
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 10,
          }}
        >
          <span>
            Report <strong>{lastExport.report_id}</strong> ({lastExport.record_count} records) stored
            via <span className="mono">{lastExport.storage_provider}</span>
          </span>
          <a
            href={lastExport.download_url}
            target="_blank"
            rel="noreferrer"
            style={{ color: "#86efac", fontWeight: 700 }}
          >
            Download Report ({lastExport.format.toUpperCase()})
          </a>
        </div>
      )}

      <div className="table-toolbar">
        <div style={{ position: "relative", flex: 1, maxWidth: 340 }}>
          <Search
            size={15}
            color="#64748b"
            style={{ position: "absolute", left: 11, top: "50%", transform: "translateY(-50%)" }}
          />
          <input
            className="search-input"
            style={{ width: "100%", paddingLeft: 34 }}
            placeholder="Search TXN ID, user, location, merchant..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>

        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          {["ALL", "APPROVE", "CHALLENGE", "BLOCK"].map((d) => (
            <button
              key={d}
              type="button"
              className="btn"
              style={{
                padding: "6px 12px",
                fontSize: "0.76rem",
                borderColor:
                  decisionFilter === d ? "rgba(59, 130, 246, 0.65)" : undefined,
                background:
                  decisionFilter === d ? "rgba(59, 130, 246, 0.2)" : undefined,
              }}
              onClick={() => setDecisionFilter(d)}
            >
              {d}
            </button>
          ))}

          <select
            value={methodFilter}
            onChange={(e) => setMethodFilter(e.target.value)}
            style={{
              background: "#141e33",
              color: "#f1f5f9",
              border: "1px solid rgba(148,163,184,0.22)",
              borderRadius: 10,
              padding: "6px 10px",
              fontSize: "0.78rem",
            }}
          >
            <option value="ALL">All Methods</option>
            <option value="UPI">UPI Only</option>
            <option value="Card">Card Only</option>
          </select>
        </div>
      </div>

      {filtered.length === 0 ? (
        <div style={{ padding: "32px 12px", textAlign: "center", color: "#64748b" }}>
          No transactions match the current filters.
        </div>
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Transaction ID</th>
                <th>User ID</th>
                <th>Payment Method</th>
                <th>Amount</th>
                <th>Location</th>
                <th>Risk Score</th>
                <th>Final Decision</th>
                <th>Timestamp</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((tx) => (
                <tr key={tx.transaction_id} onClick={() => onSelectTransaction(tx)}>
                  <td className="mono" style={{ color: "#93c5fd" }}>
                    {tx.transaction_id}
                  </td>
                  <td>{tx.user_id}</td>
                  <td>{tx.payment_method}</td>
                  <td className="mono">
                    ₹{Number(tx.amount).toLocaleString("en-IN", { minimumFractionDigits: 2 })}
                  </td>
                  <td>{tx.location}</td>
                  <td className="mono" style={{ fontWeight: 700 }}>
                    {tx.risk_score}/100
                  </td>
                  <td>
                    <span className={`decision-badge decision-${tx.decision}`}>{tx.decision}</span>
                  </td>
                  <td style={{ color: "#94a3b8", fontSize: "0.78rem" }}>
                    {new Date(tx.transaction_timestamp).toLocaleString()}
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
