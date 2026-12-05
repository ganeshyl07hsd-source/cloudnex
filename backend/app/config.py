"""Configuration settings and tunable fraud detection thresholds."""

from __future__ import annotations

import os
from typing import List
from pydantic import BaseModel, Field


class EngineConfig(BaseModel):
    """Configurable thresholds and rule weights for the fraud detection engine."""

    # Decision score boundaries (0-100)
    approve_max: int = Field(default=29, ge=0, le=98)
    challenge_max: int = Field(default=69, ge=1, le=99)

    # Amount thresholds (in INR)
    upi_high_amount: float = Field(default=25000.0, gt=0)
    upi_very_high_amount: float = Field(default=75000.0, gt=0)
    card_high_amount: float = Field(default=50000.0, gt=0)
    card_very_high_amount: float = Field(default=150000.0, gt=0)
    spending_spike_multiplier: float = Field(default=3.0, ge=1.2)
    spending_spike_min_history: int = Field(default=2, ge=1)
    spending_spike_min_amount: float = Field(default=5000.0, ge=0)

    # Velocity thresholds
    rapid_burst_window_minutes: int = Field(default=5, ge=1)
    rapid_burst_count: int = Field(default=3, ge=2)
    hourly_velocity_count: int = Field(default=6, ge=3)

    # Location / impossible travel thresholds
    geo_velocity_window_minutes: int = Field(default=45, ge=1)

    # Duplicate / repeated attempt thresholds
    repeat_attempt_window_minutes: int = Field(default=10, ge=1)
    repeat_amount_tolerance_pct: float = Field(default=0.05, ge=0.0, le=0.5)

    # Device thresholds
    shared_device_window_hours: int = Field(default=24, ge=1)
    shared_device_user_threshold: int = Field(default=2, ge=2)

    # Merchant thresholds
    suspicious_merchant_keywords: List[str] = Field(
        default_factory=lambda: [
            "CRYPTO",
            "CASINO",
            "GAMB",
            "BET",
            "MIXER",
            "DARK",
            "OFFSHORE",
            "UNVERIFIED",
            "SHADOW",
            "RISK",
            "ANON",
        ]
    )
    merchant_velocity_window_minutes: int = Field(default=15, ge=1)
    merchant_velocity_count: int = Field(default=4, ge=2)

    # Off-hours thresholds (local hour 0-4)
    off_hours_start: int = Field(default=0, ge=0, le=23)
    off_hours_end: int = Field(default=5, ge=0, le=23)
    off_hours_min_amount: float = Field(default=15000.0, ge=0)

    # Historical behavior lookback
    prior_risk_lookback_count: int = Field(default=20, ge=1)

    # Rule weights (points contributed to 0-100 risk score)
    weight_rapid_burst: int = Field(default=28, ge=0, le=100)
    weight_hourly_velocity: int = Field(default=18, ge=0, le=100)
    weight_high_amount: int = Field(default=22, ge=0, le=100)
    weight_very_high_amount: int = Field(default=35, ge=0, le=100)
    weight_spending_spike: int = Field(default=24, ge=0, le=100)
    weight_geo_velocity: int = Field(default=36, ge=0, le=100)
    weight_suspicious_merchant: int = Field(default=32, ge=0, le=100)
    weight_merchant_velocity: int = Field(default=18, ge=0, le=100)
    weight_repeat_attempt: int = Field(default=26, ge=0, le=100)
    weight_new_device: int = Field(default=18, ge=0, le=100)
    weight_shared_device: int = Field(default=30, ge=0, le=100)
    weight_prior_bad_history: int = Field(default=22, ge=0, le=100)
    weight_off_hours_high_value: int = Field(default=12, ge=0, le=100)


class Settings(BaseModel):
    """Application environment configuration."""

    storage_backend: str = os.getenv("STORAGE_BACKEND", "auto").lower()
    sqlite_db_path: str = os.getenv("SQLITE_DB_PATH", "data/fraudguard.db")
    aws_region: str = os.getenv("AWS_REGION", "ap-south-1")
    dynamodb_endpoint_url: str = os.getenv("DYNAMODB_ENDPOINT_URL", "")
    dynamodb_transactions_table: str = os.getenv(
        "DYNAMODB_TRANSACTIONS_TABLE", "FraudGuardTransactions"
    )
    dynamodb_alerts_table: str = os.getenv(
        "DYNAMODB_ALERTS_TABLE", "FraudGuardAlerts"
    )
    s3_reports_bucket: str = os.getenv("S3_REPORTS_BUCKET", "")
    s3_endpoint_url: str = os.getenv("S3_ENDPOINT_URL", "")
    local_reports_dir: str = os.getenv("LOCAL_REPORTS_DIR", "reports")
    cors_origins: List[str] = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if origin.strip()
    ]


settings = Settings()
