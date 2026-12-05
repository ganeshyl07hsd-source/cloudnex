"""Sample transaction input scenarios for testing the fraud detection engine.

All scenarios contain ONLY raw transaction inputs (never fraud labels or scores).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List


def get_sample_scenarios() -> List[Dict[str, Any]]:
    """Return the 5 demonstration scenarios with fresh relative UTC timestamps."""
    now = datetime.now(timezone.utc).replace(microsecond=0)

    def ts(minutes_offset: int) -> str:
        return (now + timedelta(minutes=minutes_offset)).isoformat()

    return [
        {
            "id": "normal_approved",
            "title": "1. Normal Transaction (Expected: APPROVE)",
            "description": "Routine low-value UPI grocery payment from a standard device and location.",
            "transactions": [
                {
                    "user_id": "USR-1001",
                    "payment_method": "UPI",
                    "amount": 1250.0,
                    "location": "Bengaluru, IN",
                    "merchant_id": "MERCH-GROCERY-01",
                    "device_id": "DEV-PIXEL-1001",
                    "timestamp": ts(0),
                }
            ],
        },
        {
            "id": "high_value_challenge",
            "title": "2. Suspicious High-Value Transaction (Expected: CHALLENGE)",
            "description": "Large ₹1,85,000 Card purchase exceeding the critical Card amount threshold.",
            "transactions": [
                {
                    "user_id": "USR-1002",
                    "payment_method": "Card",
                    "amount": 185000.0,
                    "location": "Mumbai, IN",
                    "merchant_id": "MERCH-LUXURY-88",
                    "device_id": "DEV-IPHONE-2002",
                    "timestamp": ts(0),
                }
            ],
        },
        {
            "id": "rapid_velocity_burst",
            "title": "3. Multiple Rapid Transactions (Expected: Escalating Burst)",
            "description": "Three rapid UPI payments by the same user within 2 minutes culminating in a high-value spike.",
            "transactions": [
                {
                    "user_id": "USR-1003",
                    "payment_method": "UPI",
                    "amount": 1800.0,
                    "location": "New Delhi, IN",
                    "merchant_id": "MERCH-FOOD-12",
                    "device_id": "DEV-ONEPLUS-3003",
                    "timestamp": ts(-2),
                },
                {
                    "user_id": "USR-1003",
                    "payment_method": "UPI",
                    "amount": 4500.0,
                    "location": "New Delhi, IN",
                    "merchant_id": "MERCH-RETAIL-44",
                    "device_id": "DEV-ONEPLUS-3003",
                    "timestamp": ts(-1),
                },
                {
                    "user_id": "USR-1003",
                    "payment_method": "UPI",
                    "amount": 29000.0,
                    "location": "New Delhi, IN",
                    "merchant_id": "MERCH-ELEC-77",
                    "device_id": "DEV-ONEPLUS-3003",
                    "timestamp": ts(0),
                },
            ],
        },
        {
            "id": "unusual_location_geo",
            "title": "4. Unusual Location / Geo-Velocity (Expected: BLOCK)",
            "description": "Card used in Bengaluru, IN and 10 minutes later in London, UK from an unseen device.",
            "transactions": [
                {
                    "user_id": "USR-1004",
                    "payment_method": "Card",
                    "amount": 3200.0,
                    "location": "Bengaluru, IN",
                    "merchant_id": "MERCH-CAFE-05",
                    "device_id": "DEV-MACBOOK-4004",
                    "timestamp": ts(-10),
                },
                {
                    "user_id": "USR-1004",
                    "payment_method": "Card",
                    "amount": 62000.0,
                    "location": "London, UK",
                    "merchant_id": "MERCH-TECH-19",
                    "device_id": "DEV-UNKNOWN-991",
                    "timestamp": ts(0),
                },
            ],
        },
        {
            "id": "repeated_suspicious_attempts",
            "title": "5. Repeated Suspicious Attempts (Expected: CHALLENGE -> BLOCK)",
            "description": "Repeated high-value UPI attempts to a high-risk crypto merchant within 2 minutes.",
            "transactions": [
                {
                    "user_id": "USR-1005",
                    "payment_method": "UPI",
                    "amount": 32000.0,
                    "location": "Hyderabad, IN",
                    "merchant_id": "MERCH-CRYPTO-09",
                    "device_id": "DEV-REDMI-5005",
                    "timestamp": ts(-2),
                },
                {
                    "user_id": "USR-1005",
                    "payment_method": "UPI",
                    "amount": 32000.0,
                    "location": "Hyderabad, IN",
                    "merchant_id": "MERCH-CRYPTO-09",
                    "device_id": "DEV-REDMI-5005",
                    "timestamp": ts(-1),
                },
                {
                    "user_id": "USR-1005",
                    "payment_method": "UPI",
                    "amount": 32500.0,
                    "location": "Hyderabad, IN",
                    "merchant_id": "MERCH-CRYPTO-09",
                    "device_id": "DEV-REDMI-5005",
                    "timestamp": ts(0),
                },
            ],
        },
    ]
