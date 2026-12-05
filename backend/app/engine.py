"""Deterministic rule-based & behavioral fraud detection engine."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from .config import EngineConfig
from .models import (
    ChallengeVerification,
    Decision,
    PaymentMethod,
    RiskLevel,
    Severity,
    TransactionAnalysis,
    TransactionInput,
    TriggeredRule,
    generate_transaction_id,
)


def parse_iso_timestamp(value: str | datetime) -> datetime:
    """Parse an ISO8601 string or datetime into a timezone-aware UTC datetime."""
    if isinstance(value, datetime):
        dt = value
    else:
        normalized = value.replace("Z", "+00:00")
        dt = datetime.fromisoformat(normalized)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _normalize(value: str) -> str:
    return " ".join(value.strip().lower().split())


class FraudDetectionEngine:
    """Evaluates incoming transactions against configurable rules and historical context."""

    def __init__(self, config: Optional[EngineConfig] = None) -> None:
        self.config = config or EngineConfig()

    def update_config(self, new_config: EngineConfig) -> EngineConfig:
        if new_config.approve_max >= new_config.challenge_max:
            raise ValueError("approve_max must be strictly less than challenge_max.")
        self.config = new_config
        return self.config

    def analyze(
        self,
        tx: TransactionInput,
        user_history: List[TransactionAnalysis],
        device_history: List[TransactionAnalysis],
        merchant_history: List[TransactionAnalysis],
    ) -> TransactionAnalysis:
        """Analyze a transaction deterministically without user-supplied fraud labels."""
        cfg = self.config
        tx_id = tx.transaction_id or generate_transaction_id()
        tx_dt = parse_iso_timestamp(tx.timestamp or datetime.now(timezone.utc))
        analyzed_dt = datetime.now(timezone.utc)

        triggered: List[TriggeredRule] = []

        # Filter causal prior transactions (occurring at or before tx_dt)
        prior_user = [
            item
            for item in user_history
            if parse_iso_timestamp(item.transaction_timestamp) <= tx_dt
        ]
        prior_device = [
            item
            for item in device_history
            if parse_iso_timestamp(item.transaction_timestamp) <= tx_dt
        ]
        prior_merchant = [
            item
            for item in merchant_history
            if parse_iso_timestamp(item.transaction_timestamp) <= tx_dt
        ]

        # 1. Rapid transaction burst (multiple txns in short period)
        burst_cutoff = tx_dt - timedelta(minutes=cfg.rapid_burst_window_minutes)
        burst_txns = [
            item
            for item in prior_user
            if parse_iso_timestamp(item.transaction_timestamp) >= burst_cutoff
        ]
        if len(burst_txns) >= cfg.rapid_burst_count - 1:
            total_in_window = len(burst_txns) + 1
            triggered.append(
                TriggeredRule(
                    code="RAPID_TXN_BURST",
                    name="Rapid Transaction Burst",
                    category="Velocity",
                    points=cfg.weight_rapid_burst,
                    severity=Severity.HIGH,
                    description=(
                        f"{total_in_window} transactions detected for user within "
                        f"{cfg.rapid_burst_window_minutes} minutes."
                    ),
                    evidence=(
                        f"Prior count in {cfg.rapid_burst_window_minutes}m window: "
                        f"{len(burst_txns)} (threshold >= {cfg.rapid_burst_count} total)"
                    ),
                )
            )

        # 2. Hourly transaction frequency & velocity
        hour_cutoff = tx_dt - timedelta(minutes=60)
        hour_txns = [
            item
            for item in prior_user
            if parse_iso_timestamp(item.transaction_timestamp) >= hour_cutoff
        ]
        if len(hour_txns) >= cfg.hourly_velocity_count - 1:
            triggered.append(
                TriggeredRule(
                    code="HIGH_HOURLY_VELOCITY",
                    name="High Hourly Transaction Frequency",
                    category="Velocity",
                    points=cfg.weight_hourly_velocity,
                    severity=Severity.MEDIUM,
                    description=(
                        f"{len(hour_txns) + 1} transactions by user in the last 60 minutes."
                    ),
                    evidence=(
                        f"Hourly count: {len(hour_txns) + 1} "
                        f"(threshold >= {cfg.hourly_velocity_count})"
                    ),
                )
            )

        # 3. Unusually high transaction amount (payment-method aware)
        if tx.payment_method == PaymentMethod.UPI:
            high_thresh = cfg.upi_high_amount
            very_high_thresh = cfg.upi_very_high_amount
        else:
            high_thresh = cfg.card_high_amount
            very_high_thresh = cfg.card_very_high_amount

        if tx.amount >= very_high_thresh:
            triggered.append(
                TriggeredRule(
                    code="VERY_HIGH_AMOUNT",
                    name="Extreme Transaction Amount",
                    category="Amount",
                    points=cfg.weight_very_high_amount,
                    severity=Severity.CRITICAL,
                    description=(
                        f"{tx.payment_method.value} amount ₹{tx.amount:,.2f} exceeds critical "
                        f"limit of ₹{very_high_thresh:,.2f}."
                    ),
                    evidence=f"Amount ₹{tx.amount:,.2f} >= ₹{very_high_thresh:,.2f}",
                )
            )
        elif tx.amount >= high_thresh:
            triggered.append(
                TriggeredRule(
                    code="HIGH_AMOUNT",
                    name="Elevated Transaction Amount",
                    category="Amount",
                    points=cfg.weight_high_amount,
                    severity=Severity.MEDIUM,
                    description=(
                        f"{tx.payment_method.value} amount ₹{tx.amount:,.2f} exceeds high-value "
                        f"threshold of ₹{high_thresh:,.2f}."
                    ),
                    evidence=f"Amount ₹{tx.amount:,.2f} >= ₹{high_thresh:,.2f}",
                )
            )

        # 4. Unusual spending pattern (deviation from user's historical baseline)
        baseline_txns = [
            item for item in prior_user if item.decision != Decision.BLOCK
        ]
        user_avg_amount: Optional[float] = None
        if len(baseline_txns) >= cfg.spending_spike_min_history:
            user_avg_amount = sum(t.amount for t in baseline_txns) / len(baseline_txns)
            spike_threshold = max(
                cfg.spending_spike_min_amount,
                user_avg_amount * cfg.spending_spike_multiplier,
            )
            if tx.amount >= spike_threshold:
                ratio = tx.amount / max(user_avg_amount, 1.0)
                triggered.append(
                    TriggeredRule(
                        code="SPENDING_PATTERN_SPIKE",
                        name="Unusual Spending Spike",
                        category="Behavioral",
                        points=cfg.weight_spending_spike,
                        severity=Severity.HIGH,
                        description=(
                            f"Transaction is {ratio:.1f}x above user's historical average "
                            f"(₹{user_avg_amount:,.2f})."
                        ),
                        evidence=(
                            f"Current ₹{tx.amount:,.2f} vs baseline avg "
                            f"₹{user_avg_amount:,.2f} ({len(baseline_txns)} prior txns)"
                        ),
                    )
                )

        # 4b. Off-hours high-value spending anomaly
        in_off_hours = (
            cfg.off_hours_start <= tx_dt.hour < cfg.off_hours_end
            if cfg.off_hours_start < cfg.off_hours_end
            else (tx_dt.hour >= cfg.off_hours_start or tx_dt.hour < cfg.off_hours_end)
        )
        if in_off_hours and tx.amount >= cfg.off_hours_min_amount:
            triggered.append(
                TriggeredRule(
                    code="OFF_HOURS_HIGH_VALUE",
                    name="Off-Hours High-Value Activity",
                    category="Behavioral",
                    points=cfg.weight_off_hours_high_value,
                    severity=Severity.LOW,
                    description=(
                        f"High-value transaction initiated during late-night window "
                        f"({tx_dt.strftime('%H:%M UTC')})."
                    ),
                    evidence=(
                        f"Timestamp {tx_dt.strftime('%H:%M UTC')}, amount ₹{tx.amount:,.2f}"
                    ),
                )
            )

        # 5. Multiple locations within a short period (geo-velocity)
        geo_cutoff = tx_dt - timedelta(minutes=cfg.geo_velocity_window_minutes)
        norm_current_loc = _normalize(tx.location)
        recent_diff_locs = [
            item
            for item in prior_user
            if parse_iso_timestamp(item.transaction_timestamp) >= geo_cutoff
            and _normalize(item.location) != norm_current_loc
        ]
        if recent_diff_locs:
            latest_diff = max(
                recent_diff_locs,
                key=lambda item: parse_iso_timestamp(item.transaction_timestamp),
            )
            delta_mins = (
                tx_dt - parse_iso_timestamp(latest_diff.transaction_timestamp)
            ).total_seconds() / 60.0
            triggered.append(
                TriggeredRule(
                    code="IMPOSSIBLE_GEO_VELOCITY",
                    name="Multiple Locations in Short Period",
                    category="Location",
                    points=cfg.weight_geo_velocity,
                    severity=Severity.CRITICAL,
                    description=(
                        f"Location switched from '{latest_diff.location}' to "
                        f"'{tx.location}' in {delta_mins:.1f} minutes."
                    ),
                    evidence=(
                        f"Prior txn {latest_diff.transaction_id} at '{latest_diff.location}' "
                        f"{delta_mins:.1f}m earlier (window {cfg.geo_velocity_window_minutes}m)"
                    ),
                )
            )

        # 6. Suspicious merchant activity (watchlist keywords + merchant spike)
        merchant_upper = tx.merchant_id.upper()
        matched_keywords = [
            kw for kw in cfg.suspicious_merchant_keywords if kw.upper() in merchant_upper
        ]
        if matched_keywords:
            triggered.append(
                TriggeredRule(
                    code="SUSPICIOUS_MERCHANT",
                    name="High-Risk Merchant Indicator",
                    category="Merchant",
                    points=cfg.weight_suspicious_merchant,
                    severity=Severity.HIGH,
                    description=(
                        f"Merchant '{tx.merchant_id}' matched high-risk merchant watchlist "
                        f"({', '.join(matched_keywords)})."
                    ),
                    evidence=f"Matched risk token(s): {', '.join(matched_keywords)}",
                )
            )

        merchant_cutoff = tx_dt - timedelta(minutes=cfg.merchant_velocity_window_minutes)
        recent_merchant_hits = [
            item
            for item in prior_merchant
            if parse_iso_timestamp(item.transaction_timestamp) >= merchant_cutoff
        ]
        if len(recent_merchant_hits) >= cfg.merchant_velocity_count - 1:
            triggered.append(
                TriggeredRule(
                    code="MERCHANT_VELOCITY_SPIKE",
                    name="Anomalous Merchant Activity Spike",
                    category="Merchant",
                    points=cfg.weight_merchant_velocity,
                    severity=Severity.MEDIUM,
                    description=(
                        f"Merchant '{tx.merchant_id}' received {len(recent_merchant_hits) + 1} "
                        f"transactions within {cfg.merchant_velocity_window_minutes} minutes."
                    ),
                    evidence=(
                        f"{len(recent_merchant_hits) + 1} hits in "
                        f"{cfg.merchant_velocity_window_minutes}m window"
                    ),
                )
            )

        # 7. Repeated transaction attempts (duplicate/near-duplicate amount & merchant)
        repeat_cutoff = tx_dt - timedelta(minutes=cfg.repeat_attempt_window_minutes)
        norm_merchant = _normalize(tx.merchant_id)
        repeat_matches = []
        for item in prior_user:
            item_dt = parse_iso_timestamp(item.transaction_timestamp)
            if item_dt < repeat_cutoff:
                continue
            if _normalize(item.merchant_id) != norm_merchant:
                continue
            diff_ratio = abs(item.amount - tx.amount) / max(tx.amount, 1.0)
            if diff_ratio <= cfg.repeat_amount_tolerance_pct:
                repeat_matches.append(item)

        if repeat_matches:
            triggered.append(
                TriggeredRule(
                    code="REPEATED_TXN_ATTEMPT",
                    name="Repeated Transaction Attempt",
                    category="Behavior",
                    points=cfg.weight_repeat_attempt,
                    severity=Severity.HIGH,
                    description=(
                        f"Detected {len(repeat_matches)} prior similar attempt(s) to "
                        f"'{tx.merchant_id}' around ₹{tx.amount:,.2f} within "
                        f"{cfg.repeat_attempt_window_minutes} minutes."
                    ),
                    evidence=(
                        f"Matching prior txn(s): "
                        f"{', '.join(m.transaction_id for m in repeat_matches[:3])}"
                    ),
                )
            )

        # 8. Unusual device activity (new device for returning user / shared device across users)
        norm_device = _normalize(tx.device_id)
        if prior_user:
            known_devices = {_normalize(item.device_id) for item in prior_user}
            if norm_device not in known_devices:
                triggered.append(
                    TriggeredRule(
                        code="UNSEEN_USER_DEVICE",
                        name="Unrecognized Device for User",
                        category="Device",
                        points=cfg.weight_new_device,
                        severity=Severity.MEDIUM,
                        description=(
                            f"Device '{tx.device_id}' has never been seen in user "
                            f"'{tx.user_id}' history ({len(known_devices)} known device(s))."
                        ),
                        evidence=f"Known user devices: {', '.join(sorted(known_devices)[:3])}",
                    )
                )

        shared_cutoff = tx_dt - timedelta(hours=cfg.shared_device_window_hours)
        device_users = {
            _normalize(item.user_id)
            for item in prior_device
            if parse_iso_timestamp(item.transaction_timestamp) >= shared_cutoff
        }
        device_users.add(_normalize(tx.user_id))
        if len(device_users) >= cfg.shared_device_user_threshold:
            triggered.append(
                TriggeredRule(
                    code="SHARED_DEVICE_ANOMALY",
                    name="Device Shared Across Multiple Accounts",
                    category="Device",
                    points=cfg.weight_shared_device,
                    severity=Severity.HIGH,
                    description=(
                        f"Device '{tx.device_id}' was used by {len(device_users)} distinct "
                        f"accounts in the last {cfg.shared_device_window_hours} hours."
                    ),
                    evidence=f"Distinct user count on device: {len(device_users)}",
                )
            )

        # 9. Previous transaction history of the user (prior blocked or challenged txns)
        recent_history = sorted(
            prior_user,
            key=lambda item: parse_iso_timestamp(item.transaction_timestamp),
            reverse=True,
        )[: cfg.prior_risk_lookback_count]
        prior_blocks = sum(1 for t in recent_history if t.decision == Decision.BLOCK)
        prior_challenges = sum(
            1 for t in recent_history if t.decision == Decision.CHALLENGE
        )
        if prior_blocks >= 1 or prior_challenges >= 2:
            triggered.append(
                TriggeredRule(
                    code="PRIOR_RISK_HISTORY",
                    name="Elevated User Risk History",
                    category="History",
                    points=cfg.weight_prior_bad_history,
                    severity=Severity.HIGH,
                    description=(
                        f"User history contains {prior_blocks} blocked and "
                        f"{prior_challenges} challenged transaction(s) in recent activity."
                    ),
                    evidence=(
                        f"Lookback {len(recent_history)} txns: {prior_blocks} BLOCK, "
                        f"{prior_challenges} CHALLENGE"
                    ),
                )
            )

        # Aggregate score, risk level, decision, and explanation
        raw_score = sum(rule.points for rule in triggered)
        risk_score = max(0, min(100, raw_score))

        if risk_score <= cfg.approve_max:
            decision = Decision.APPROVE
            risk_level = RiskLevel.LOW
        elif risk_score <= cfg.challenge_max:
            decision = Decision.CHALLENGE
            risk_level = RiskLevel.MEDIUM if risk_score < 50 else RiskLevel.HIGH
        else:
            decision = Decision.BLOCK
            risk_level = RiskLevel.CRITICAL

        detected_patterns = [rule.name for rule in triggered]
        explanation = self._build_explanation(
            tx=tx,
            decision=decision,
            risk_score=risk_score,
            triggered=triggered,
            prior_count=len(prior_user),
        )
        verification = self._build_verification(tx=tx, decision=decision, tx_id=tx_id)

        historical_context: Dict[str, Any] = {
            "user_prior_transactions": len(prior_user),
            "user_average_amount": round(user_avg_amount, 2)
            if user_avg_amount is not None
            else None,
            "user_prior_blocks": prior_blocks,
            "user_prior_challenges": prior_challenges,
            "burst_window_prior_count": len(burst_txns),
            "hourly_window_prior_count": len(hour_txns),
        }

        return TransactionAnalysis(
            transaction_id=tx_id,
            user_id=tx.user_id,
            payment_method=tx.payment_method,
            amount=tx.amount,
            location=tx.location,
            merchant_id=tx.merchant_id,
            device_id=tx.device_id,
            transaction_timestamp=tx_dt.isoformat(),
            analyzed_at=analyzed_dt.isoformat(),
            risk_score=risk_score,
            risk_level=risk_level,
            decision=decision,
            detected_patterns=detected_patterns,
            triggered_rules=triggered,
            explanation=explanation,
            verification=verification,
            historical_context=historical_context,
        )

    @staticmethod
    def _build_explanation(
        tx: TransactionInput,
        decision: Decision,
        risk_score: int,
        triggered: List[TriggeredRule],
        prior_count: int,
    ) -> str:
        if not triggered:
            return (
                f"Transaction approved automatically (risk score {risk_score}/100). "
                f"Amount ₹{tx.amount:,.2f} via {tx.payment_method.value} at '{tx.merchant_id}' "
                f"from '{tx.location}' aligns with normal behavioral, velocity, and device "
                f"thresholds across {prior_count} prior user transaction(s)."
            )

        top_reasons = "; ".join(f"{r.name} (+{r.points})" for r in triggered[:4])
        if len(triggered) > 4:
            top_reasons += f"; and {len(triggered) - 4} more indicator(s)"

        if decision == Decision.APPROVE:
            return (
                f"Transaction approved with low overall risk ({risk_score}/100). "
                f"Minor signal noted ({top_reasons}), remaining below the challenge threshold."
            )
        if decision == Decision.CHALLENGE:
            return (
                f"Transaction flagged for step-up verification (risk score {risk_score}/100). "
                f"Detected {len(triggered)} suspicious indicator(s): {top_reasons}. "
                f"Additional customer authentication is required before settlement."
            )
        return (
            f"Transaction blocked automatically due to severe fraud risk "
            f"(risk score {risk_score}/100). Detected {len(triggered)} high-risk indicator(s): "
            f"{top_reasons}. A fraud alert has been logged for review."
        )

    @staticmethod
    def _build_verification(
        tx: TransactionInput, decision: Decision, tx_id: str
    ) -> Optional[ChallengeVerification]:
        if decision != Decision.CHALLENGE:
            return None
        if tx.payment_method == PaymentMethod.UPI:
            return ChallengeVerification(
                required=True,
                challenge_type="UPI Step-Up PIN + App Biometric Confirmation",
                instructions=(
                    "Simulated Verification: Prompt user in UPI app for secondary biometric "
                    "confirmation and dynamic 6-digit OTP verification before releasing payment."
                ),
                verification_code_hint=f"SIM-UPI-{tx_id[-4:]}",
            )
        return ChallengeVerification(
            required=True,
            challenge_type="3-D Secure 2.0 OTP + Out-of-Band Device Approval",
            instructions=(
                "Simulated Verification: Require 6-digit dynamic 3DS OTP sent to registered "
                "mobile number plus trusted-device push confirmation."
            ),
            verification_code_hint=f"SIM-3DS-{tx_id[-4:]}",
        )
