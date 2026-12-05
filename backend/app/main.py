"""FastAPI application for FRAUDGUARD AI – Real-Time UPI/Card Fraud Detection System."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
import uuid

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import EngineConfig, settings
from .engine import FraudDetectionEngine
from .models import (
    AlertStatusUpdate,
    DashboardMetrics,
    Decision,
    FraudAlert,
    PaymentMethod,
    ReportExportResponse,
    RiskLevel,
    TransactionAnalysis,
    TransactionInput,
)
from .reports import ReportExporter
from .seed import get_sample_scenarios
from .storage import StorageRepository, create_repository


def create_app(repo: Optional[StorageRepository] = None) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    app = FastAPI(
        title="FRAUDGUARD AI",
        description="Real-Time UPI/Card Fraud Detection System",
        version="1.0.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins or ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    repository = repo or create_repository()
    engine = FraudDetectionEngine(EngineConfig())
    exporter = ReportExporter()

    app.state.repository = repository
    app.state.engine = engine
    app.state.exporter = exporter

    def _process_transaction(payload: TransactionInput) -> TransactionAnalysis:
        user_history = repository.get_user_history(payload.user_id)
        device_history = repository.get_device_history(payload.device_id)
        merchant_history = repository.get_merchant_history(payload.merchant_id)

        analysis = engine.analyze(
            tx=payload,
            user_history=user_history,
            device_history=device_history,
            merchant_history=merchant_history,
        )
        repository.save_transaction(analysis)

        if analysis.decision in (Decision.CHALLENGE, Decision.BLOCK):
            alert = FraudAlert(
                alert_id=f"ALT-{uuid.uuid4().hex[:8].upper()}",
                transaction_id=analysis.transaction_id,
                user_id=analysis.user_id,
                payment_method=analysis.payment_method,
                amount=analysis.amount,
                location=analysis.location,
                merchant_id=analysis.merchant_id,
                device_id=analysis.device_id,
                risk_score=analysis.risk_score,
                risk_level=analysis.risk_level,
                decision=analysis.decision,
                top_patterns=analysis.detected_patterns[:4],
                summary=analysis.explanation,
                created_at=analysis.analyzed_at,
                status="OPEN",
            )
            repository.save_alert(alert)

        return analysis

    @app.get("/api/health")
    def health_check() -> Dict[str, Any]:
        return {
            "status": "healthy",
            "service": "FRAUDGUARD AI",
            "storage_backend": repository.backend_name,
            "s3_bucket_configured": bool(settings.s3_reports_bucket),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    @app.get("/api/config", response_model=EngineConfig)
    def get_config() -> EngineConfig:
        return engine.config

    @app.put("/api/config", response_model=EngineConfig)
    def update_config(new_config: EngineConfig) -> EngineConfig:
        try:
            return engine.update_config(new_config)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/config/reset", response_model=EngineConfig)
    def reset_config() -> EngineConfig:
        return engine.update_config(EngineConfig())

    @app.post("/api/transactions/analyze", response_model=TransactionAnalysis)
    def analyze_transaction(payload: TransactionInput) -> TransactionAnalysis:
        return _process_transaction(payload)

    @app.get("/api/transactions", response_model=List[TransactionAnalysis])
    def list_transactions(
        decision: Optional[Decision] = None,
        payment_method: Optional[PaymentMethod] = None,
        search: Optional[str] = None,
        limit: int = Query(default=250, ge=1, le=1000),
    ) -> List[TransactionAnalysis]:
        items = repository.list_transactions(limit=limit)
        if decision:
            items = [t for t in items if t.decision == decision]
        if payment_method:
            items = [t for t in items if t.payment_method == payment_method]
        if search:
            q = search.strip().lower()
            items = [
                t
                for t in items
                if q in t.transaction_id.lower()
                or q in t.user_id.lower()
                or q in t.location.lower()
                or q in t.merchant_id.lower()
                or q in t.device_id.lower()
            ]
        return items

    @app.get("/api/transactions/{transaction_id}", response_model=TransactionAnalysis)
    def get_transaction(transaction_id: str) -> TransactionAnalysis:
        found = repository.get_transaction(transaction_id)
        if not found:
            raise HTTPException(status_code=404, detail="Transaction not found.")
        return found

    @app.get("/api/alerts", response_model=List[FraudAlert])
    def list_alerts(limit: int = Query(default=100, ge=1, le=500)) -> List[FraudAlert]:
        return repository.list_alerts(limit=limit)

    @app.patch("/api/alerts/{alert_id}", response_model=FraudAlert)
    def update_alert_status(alert_id: str, body: AlertStatusUpdate) -> FraudAlert:
        allowed = {"OPEN", "REVIEWED", "ESCALATED", "DISMISSED"}
        status_clean = body.status.strip().upper()
        if status_clean not in allowed:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid status. Allowed: {', '.join(sorted(allowed))}",
            )
        updated = repository.update_alert_status(alert_id, status_clean)
        if not updated:
            raise HTTPException(status_code=404, detail="Alert not found.")
        return updated

    @app.get("/api/dashboard", response_model=DashboardMetrics)
    def get_dashboard() -> DashboardMetrics:
        txns = repository.list_transactions(limit=1000)
        alerts = repository.list_alerts(limit=200)

        total = len(txns)
        approved = sum(1 for t in txns if t.decision == Decision.APPROVE)
        challenged = sum(1 for t in txns if t.decision == Decision.CHALLENGE)
        blocked = sum(1 for t in txns if t.decision == Decision.BLOCK)

        avg_risk = round(sum(t.risk_score for t in txns) / total, 1) if total else 0.0
        total_vol = round(sum(t.amount for t in txns), 2)
        blocked_vol = round(
            sum(t.amount for t in txns if t.decision == Decision.BLOCK), 2
        )

        # Risk distribution buckets computed directly from stored transactions
        low_count = sum(1 for t in txns if t.risk_level == RiskLevel.LOW)
        med_count = sum(1 for t in txns if t.risk_level == RiskLevel.MEDIUM)
        high_count = sum(1 for t in txns if t.risk_level == RiskLevel.HIGH)
        crit_count = sum(1 for t in txns if t.risk_level == RiskLevel.CRITICAL)

        risk_distribution = [
            {"bucket": "0-29 (Low)", "count": low_count, "level": "LOW"},
            {"bucket": "30-49 (Medium)", "count": med_count, "level": "MEDIUM"},
            {"bucket": "50-69 (High)", "count": high_count, "level": "HIGH"},
            {"bucket": "70-100 (Critical)", "count": crit_count, "level": "CRITICAL"},
        ]

        decision_breakdown = [
            {"decision": "APPROVE", "count": approved},
            {"decision": "CHALLENGE", "count": challenged},
            {"decision": "BLOCK", "count": blocked},
        ]

        upi_txns = [t for t in txns if t.payment_method == PaymentMethod.UPI]
        card_txns = [t for t in txns if t.payment_method == PaymentMethod.CARD]
        payment_method_breakdown = [
            {
                "method": "UPI",
                "count": len(upi_txns),
                "volume": round(sum(t.amount for t in upi_txns), 2),
                "flagged": sum(1 for t in upi_txns if t.decision != Decision.APPROVE),
            },
            {
                "method": "Card",
                "count": len(card_txns),
                "volume": round(sum(t.amount for t in card_txns), 2),
                "flagged": sum(1 for t in card_txns if t.decision != Decision.APPROVE),
            },
        ]

        # Chronological activity timeline (up to last 20 transactions ordered oldest -> newest)
        ordered = sorted(txns, key=lambda t: t.analyzed_at)[-20:]
        activity_timeline = [
            {
                "transaction_id": t.transaction_id,
                "label": t.transaction_id[-6:],
                "risk_score": t.risk_score,
                "amount": t.amount,
                "decision": t.decision.value,
                "timestamp": t.transaction_timestamp,
            }
            for t in ordered
        ]

        open_alerts_count = sum(1 for a in alerts if a.status == "OPEN")

        return DashboardMetrics(
            total_transactions=total,
            approved_count=approved,
            challenged_count=challenged,
            blocked_count=blocked,
            approval_rate=round((approved / total) * 100, 1) if total else 0.0,
            challenge_rate=round((challenged / total) * 100, 1) if total else 0.0,
            block_rate=round((blocked / total) * 100, 1) if total else 0.0,
            average_risk_score=avg_risk,
            total_volume=total_vol,
            blocked_volume=blocked_vol,
            active_alerts_count=open_alerts_count,
            risk_distribution=risk_distribution,
            decision_breakdown=decision_breakdown,
            payment_method_breakdown=payment_method_breakdown,
            activity_timeline=activity_timeline,
            recent_alerts=alerts[:12],
            storage_backend=repository.backend_name,
        )

    @app.get("/api/scenarios")
    def list_scenarios() -> List[Dict[str, Any]]:
        return get_sample_scenarios()

    @app.post("/api/scenarios/run-demo", response_model=List[TransactionAnalysis])
    def run_demo_scenarios() -> List[TransactionAnalysis]:
        results: List[TransactionAnalysis] = []
        for scenario in get_sample_scenarios():
            for raw_tx in scenario["transactions"]:
                tx_input = TransactionInput.model_validate(raw_tx)
                results.append(_process_transaction(tx_input))
        return results

    @app.delete("/api/data/reset")
    def reset_all_data() -> Dict[str, str]:
        repository.clear_all()
        return {"status": "cleared"}

    @app.post("/api/reports/export", response_model=ReportExportResponse)
    def export_report(format: str = Query(default="csv")) -> ReportExportResponse:
        txns = repository.list_transactions(limit=1000)
        alerts = repository.list_alerts(limit=500)
        try:
            return exporter.export(transactions=txns, alerts=alerts, fmt=format)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/reports/download/{filename}")
    def download_local_report(filename: str) -> FileResponse:
        safe_name = Path(filename).name
        file_path = exporter.local_dir / safe_name
        if not file_path.exists() or not file_path.is_file():
            raise HTTPException(status_code=404, detail="Report file not found.")
        media_type = (
            "application/json" if safe_name.endswith(".json") else "text/csv"
        )
        return FileResponse(path=file_path, media_type=media_type, filename=safe_name)

    # Serve built React frontend in single-container AWS deployments if dist exists
    frontend_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if frontend_dist.exists() and frontend_dist.is_dir():
        app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="spa")

    return app


app = create_app()
