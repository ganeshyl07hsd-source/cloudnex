"""AWS S3 integration with local downloadable report fallback."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
import io
import json
from pathlib import Path
from typing import List
import uuid

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from .config import settings
from .models import FraudAlert, ReportExportResponse, TransactionAnalysis


class ReportExporter:
    """Generates JSON/CSV fraud audit reports and stores them in S3 or local disk."""

    def __init__(self) -> None:
        self.local_dir = Path(settings.local_reports_dir)
        self.local_dir.mkdir(parents=True, exist_ok=True)

    def export(
        self,
        transactions: List[TransactionAnalysis],
        alerts: List[FraudAlert],
        fmt: str = "csv",
    ) -> ReportExportResponse:
        fmt_clean = fmt.strip().lower()
        if fmt_clean not in {"csv", "json"}:
            raise ValueError("Unsupported report format. Use 'csv' or 'json'.")

        now = datetime.now(timezone.utc)
        report_id = f"RPT-{now.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6].upper()}"
        filename = f"{report_id}.{fmt_clean}"

        if fmt_clean == "json":
            payload_bytes = json.dumps(
                {
                    "report_id": report_id,
                    "generated_at": now.isoformat(),
                    "total_transactions": len(transactions),
                    "total_alerts": len(alerts),
                    "transactions": [t.model_dump(mode="json") for t in transactions],
                    "alerts": [a.model_dump(mode="json") for a in alerts],
                },
                indent=2,
            ).encode("utf-8")
            content_type = "application/json"
        else:
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow(
                [
                    "Transaction ID",
                    "User ID",
                    "Payment Method",
                    "Amount",
                    "Location",
                    "Merchant ID",
                    "Device ID",
                    "Risk Score",
                    "Risk Level",
                    "Decision",
                    "Detected Patterns",
                    "Explanation",
                    "Transaction Timestamp",
                    "Analyzed At",
                ]
            )
            for t in transactions:
                writer.writerow(
                    [
                        t.transaction_id,
                        t.user_id,
                        t.payment_method.value,
                        f"{t.amount:.2f}",
                        t.location,
                        t.merchant_id,
                        t.device_id,
                        t.risk_score,
                        t.risk_level.value,
                        t.decision.value,
                        " | ".join(t.detected_patterns) or "None",
                        t.explanation,
                        t.transaction_timestamp,
                        t.analyzed_at,
                    ]
                )
            payload_bytes = buf.getvalue().encode("utf-8")
            content_type = "text/csv"

        # Try AWS S3 upload when S3_REPORTS_BUCKET is configured
        if settings.s3_reports_bucket:
            try:
                s3_kwargs = {"region_name": settings.aws_region}
                if settings.s3_endpoint_url:
                    s3_kwargs["endpoint_url"] = settings.s3_endpoint_url
                s3_client = boto3.client("s3", **s3_kwargs)
                s3_key = f"fraudguard-reports/{filename}"
                s3_client.put_object(
                    Bucket=settings.s3_reports_bucket,
                    Key=s3_key,
                    Body=payload_bytes,
                    ContentType=content_type,
                )
                presigned_url = s3_client.generate_presigned_url(
                    "get_object",
                    Params={"Bucket": settings.s3_reports_bucket, "Key": s3_key},
                    ExpiresIn=3600,
                )
                return ReportExportResponse(
                    report_id=report_id,
                    format=fmt_clean,
                    record_count=len(transactions),
                    storage_provider="aws_s3",
                    location=f"s3://{settings.s3_reports_bucket}/{s3_key}",
                    download_url=presigned_url,
                    generated_at=now.isoformat(),
                )
            except (BotoCoreError, ClientError):
                # Fallback gracefully to local file download if S3 is unreachable
                pass

        local_path = self.local_dir / filename
        local_path.write_bytes(payload_bytes)
        return ReportExportResponse(
            report_id=report_id,
            format=fmt_clean,
            record_count=len(transactions),
            storage_provider="local_s3_staging",
            location=str(local_path),
            download_url=f"/api/reports/download/{filename}",
            generated_at=now.isoformat(),
        )
