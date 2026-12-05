# FRAUDGUARD AI – Real-Time UPI/Card Fraud Detection System

FRAUDGUARD AI is a full-stack real-time transaction fraud detection web application built with **React**, **FastAPI**, **AWS DynamoDB** (with automatic local SQLite fallback), and **AWS S3** downloadable audit reporting.

Users submit **only raw transaction details**—never fraud labels or risk scores. The backend engine independently evaluates transaction velocity, spending anomalies, geo-velocity, suspicious merchants, repeated attempts, device anomalies, and user history to return an explainable `0–100` risk score and an automatic `APPROVE`, `CHALLENGE`, or `BLOCK` decision.

## Key Capabilities

- **Strict Input-Only Transaction Form**: Auto-generated `Transaction ID`, `User ID`, `Payment Method` (`UPI` / `Card`), `Amount`, `Location`, `Merchant ID`, `Device ID`, and auto-generated `Timestamp` (with optional testing override).
- **Deterministic Rule & Behavioral Engine** (`backend/app/engine.py`):
  - Rapid transaction burst detection (`RAPID_TXN_BURST`)
  - Hourly frequency & velocity (`HIGH_HOURLY_VELOCITY`)
  - Payment-method-aware high/critical amount limits (`HIGH_AMOUNT`, `VERY_HIGH_AMOUNT`)
  - Historical baseline spending spike & off-hours anomalies (`SPENDING_PATTERN_SPIKE`, `OFF_HOURS_HIGH_VALUE`)
  - Impossible travel / multiple locations in short period (`IMPOSSIBLE_GEO_VELOCITY`)
  - Suspicious merchant watchlist & merchant velocity spikes (`SUSPICIOUS_MERCHANT`, `MERCHANT_VELOCITY_SPIKE`)
  - Repeated transaction attempts (`REPEATED_TXN_ATTEMPT`)
  - Unrecognized device & shared multi-account device rings (`UNSEEN_USER_DEVICE`, `SHARED_DEVICE_ANOMALY`)
  - Prior high-risk user history (`PRIOR_RISK_HISTORY`)
- **Configurable Classification Thresholds** (`0–29: APPROVE`, `30–69: CHALLENGE`, `70–100: BLOCK`).
- **Administrator Dashboard**: Live KPI cards, chronological activity & risk trend chart, risk distribution chart, channel breakdown, and actionable Fraud Alerts table.
- **AWS Portable Architecture**: Ready for Amazon DynamoDB (`FraudGuardTransactions`, `FraudGuardAlerts`), Amazon S3 report exports, and containerized deployment via `Dockerfile` + `aws/template.yaml`.

## Local Development

### 1. Backend (FastAPI)

```powershell
python -m venv backend\.venv
backend\.venv\Scripts\python -m pip install -r backend\requirements.txt
backend\.venv\Scripts\python -m uvicorn backend.app.main:app --reload --port 8000
```

### 2. Frontend (React + Vite)

```powershell
npm --prefix frontend install
npm --prefix frontend run dev
```

Open `http://localhost:5173`.

### 3. Run Automated Tests

```powershell
backend\.venv\Scripts\python -m pytest backend\tests -v
```

## AWS Deployment

1. Deploy infrastructure using `aws/template.yaml` (creates DynamoDB tables, S3 bucket, and IAM role).
2. Build and deploy the container using `Dockerfile` (serves both the FastAPI REST API and built React SPA on port `8000`).
3. Configure environment variables (`.env.example`):
   - `STORAGE_BACKEND=dynamodb`
   - `DYNAMODB_TRANSACTIONS_TABLE` / `DYNAMODB_ALERTS_TABLE`
   - `S3_REPORTS_BUCKET`
   - `AWS_REGION`
