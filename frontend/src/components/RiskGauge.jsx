import React from "react";

function getScoreColor(score, thresholds) {
  const approveMax = thresholds?.approve_max ?? 29;
  const challengeMax = thresholds?.challenge_max ?? 69;
  if (score <= approveMax) return "#22c55e";
  if (score <= challengeMax) return "#f97316";
  return "#ef4444";
}

export default function RiskGauge({ score = 0, thresholds }) {
  const clamped = Math.max(0, Math.min(100, Number(score) || 0));
  const color = getScoreColor(clamped, thresholds);

  // Semi-circle arc geometry
  const radius = 78;
  const cx = 100;
  const cy = 96;
  const circumference = Math.PI * radius;
  const strokeDashoffset = circumference - (clamped / 100) * circumference;

  return (
    <div style={{ textAlign: "center" }}>
      <svg viewBox="0 0 200 118" style={{ width: "100%", maxWidth: 220, overflow: "visible" }}>
        <path
          d={`M ${cx - radius} ${cy} A ${radius} ${radius} 0 0 1 ${cx + radius} ${cy}`}
          fill="none"
          stroke="rgba(148, 163, 184, 0.16)"
          strokeWidth="14"
          strokeLinecap="round"
        />
        <path
          d={`M ${cx - radius} ${cy} A ${radius} ${radius} 0 0 1 ${cx + radius} ${cy}`}
          fill="none"
          stroke={color}
          strokeWidth="14"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={strokeDashoffset}
          style={{ transition: "stroke-dashoffset 0.45s ease, stroke 0.25s ease" }}
        />
        <text
          x={cx}
          y={cy - 18}
          textAnchor="middle"
          fill="#f8fafc"
          fontSize="32"
          fontWeight="800"
          fontFamily="JetBrains Mono, monospace"
        >
          {clamped}
        </text>
        <text
          x={cx}
          y={cy + 2}
          textAnchor="middle"
          fill="#94a3b8"
          fontSize="11"
          fontWeight="600"
        >
          RISK SCORE / 100
        </text>
      </svg>

      <div style={{ marginTop: 4 }}>
        <div className="progress-track">
          <div
            className="progress-fill"
            style={{ width: `${clamped}%`, backgroundColor: color }}
          />
        </div>
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            fontSize: "0.68rem",
            color: "#94a3b8",
            marginTop: 5,
          }}
        >
          <span>0 Approve</span>
          <span>{thresholds?.approve_max ?? 29}</span>
          <span>{thresholds?.challenge_max ?? 69}</span>
          <span>100 Block</span>
        </div>
      </div>
    </div>
  );
}
