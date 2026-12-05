"""Persistence layer with AWS DynamoDB integration and automatic SQLite fallback."""

from __future__ import annotations

from abc import ABC, abstractmethod
from decimal import Decimal
import json
import os
from pathlib import Path
import sqlite3
import threading
from typing import Any, Dict, List, Optional

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from .config import settings
from .models import FraudAlert, TransactionAnalysis


def _to_dynamo(obj: Any) -> Any:
    """Recursively convert floats to Decimal for DynamoDB compatibility."""
    if isinstance(obj, float):
        return Decimal(str(obj))
    if isinstance(obj, dict):
        return {k: _to_dynamo(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_to_dynamo(v) for v in obj]
    return obj


def _from_dynamo(obj: Any) -> Any:
    """Recursively convert DynamoDB Decimal values back to float/int."""
    if isinstance(obj, Decimal):
        return int(obj) if obj % 1 == 0 else float(obj)
    if isinstance(obj, dict):
        return {k: _from_dynamo(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_from_dynamo(v) for v in obj]
    return obj


class StorageRepository(ABC):
    """Abstract storage contract for transactions and fraud alerts."""

    backend_name: str = "unknown"

    @abstractmethod
    def save_transaction(self, analysis: TransactionAnalysis) -> None:
        raise NotImplementedError

    @abstractmethod
    def get_transaction(self, transaction_id: str) -> Optional[TransactionAnalysis]:
        raise NotImplementedError

    @abstractmethod
    def list_transactions(self, limit: int = 500) -> List[TransactionAnalysis]:
        raise NotImplementedError

    @abstractmethod
    def get_user_history(self, user_id: str) -> List[TransactionAnalysis]:
        raise NotImplementedError

    @abstractmethod
    def get_device_history(self, device_id: str) -> List[TransactionAnalysis]:
        raise NotImplementedError

    @abstractmethod
    def get_merchant_history(self, merchant_id: str) -> List[TransactionAnalysis]:
        raise NotImplementedError

    @abstractmethod
    def save_alert(self, alert: FraudAlert) -> None:
        raise NotImplementedError

    @abstractmethod
    def list_alerts(self, limit: int = 200) -> List[FraudAlert]:
        raise NotImplementedError

    @abstractmethod
    def update_alert_status(self, alert_id: str, status: str) -> Optional[FraudAlert]:
        raise NotImplementedError

    @abstractmethod
    def clear_all(self) -> None:
        raise NotImplementedError


class SQLiteRepository(StorageRepository):
    """Local SQLite repository used offline or when DynamoDB is not configured."""

    backend_name = "sqlite"

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        with self._lock, self._conn:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS transactions (
                    transaction_id TEXT PRIMARY KEY,
                    user_id_norm TEXT NOT NULL,
                    device_id_norm TEXT NOT NULL,
                    merchant_id_norm TEXT NOT NULL,
                    transaction_timestamp TEXT NOT NULL,
                    analyzed_at TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    risk_score INTEGER NOT NULL,
                    payload TEXT NOT NULL
                )
                """
            )
            self._conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_tx_user ON transactions(user_id_norm)"
            )
            self._conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_tx_device ON transactions(device_id_norm)"
            )
            self._conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_tx_merchant ON transactions(merchant_id_norm)"
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS fraud_alerts (
                    alert_id TEXT PRIMARY KEY,
                    transaction_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    status TEXT NOT NULL,
                    payload TEXT NOT NULL
                )
                """
            )

    def save_transaction(self, analysis: TransactionAnalysis) -> None:
        payload = analysis.model_dump_json()
        with self._lock, self._conn:
            self._conn.execute(
                """
                INSERT OR REPLACE INTO transactions (
                    transaction_id, user_id_norm, device_id_norm, merchant_id_norm,
                    transaction_timestamp, analyzed_at, decision, risk_score, payload
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    analysis.transaction_id,
                    analysis.user_id.strip().lower(),
                    analysis.device_id.strip().lower(),
                    analysis.merchant_id.strip().lower(),
                    analysis.transaction_timestamp,
                    analysis.analyzed_at,
                    analysis.decision.value,
                    analysis.risk_score,
                    payload,
                ),
            )

    def get_transaction(self, transaction_id: str) -> Optional[TransactionAnalysis]:
        with self._lock:
            row = self._conn.execute(
                "SELECT payload FROM transactions WHERE transaction_id = ?",
                (transaction_id,),
            ).fetchone()
        if not row:
            return None
        return TransactionAnalysis.model_validate_json(row["payload"])

    def list_transactions(self, limit: int = 500) -> List[TransactionAnalysis]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT payload FROM transactions ORDER BY analyzed_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [TransactionAnalysis.model_validate_json(r["payload"]) for r in rows]

    def get_user_history(self, user_id: str) -> List[TransactionAnalysis]:
        norm = user_id.strip().lower()
        with self._lock:
            rows = self._conn.execute(
                "SELECT payload FROM transactions WHERE user_id_norm = ? ORDER BY transaction_timestamp ASC",
                (norm,),
            ).fetchall()
        return [TransactionAnalysis.model_validate_json(r["payload"]) for r in rows]

    def get_device_history(self, device_id: str) -> List[TransactionAnalysis]:
        norm = device_id.strip().lower()
        with self._lock:
            rows = self._conn.execute(
                "SELECT payload FROM transactions WHERE device_id_norm = ? ORDER BY transaction_timestamp ASC",
                (norm,),
            ).fetchall()
        return [TransactionAnalysis.model_validate_json(r["payload"]) for r in rows]

    def get_merchant_history(self, merchant_id: str) -> List[TransactionAnalysis]:
        norm = merchant_id.strip().lower()
        with self._lock:
            rows = self._conn.execute(
                "SELECT payload FROM transactions WHERE merchant_id_norm = ? ORDER BY transaction_timestamp ASC",
                (norm,),
            ).fetchall()
        return [TransactionAnalysis.model_validate_json(r["payload"]) for r in rows]

    def save_alert(self, alert: FraudAlert) -> None:
        payload = alert.model_dump_json()
        with self._lock, self._conn:
            self._conn.execute(
                """
                INSERT OR REPLACE INTO fraud_alerts (
                    alert_id, transaction_id, created_at, status, payload
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (
                    alert.alert_id,
                    alert.transaction_id,
                    alert.created_at,
                    alert.status,
                    payload,
                ),
            )

    def list_alerts(self, limit: int = 200) -> List[FraudAlert]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT payload FROM fraud_alerts ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [FraudAlert.model_validate_json(r["payload"]) for r in rows]

    def update_alert_status(self, alert_id: str, status: str) -> Optional[FraudAlert]:
        with self._lock, self._conn:
            row = self._conn.execute(
                "SELECT payload FROM fraud_alerts WHERE alert_id = ?", (alert_id,)
            ).fetchone()
            if not row:
                return None
            alert = FraudAlert.model_validate_json(row["payload"])
            alert.status = status
            self._conn.execute(
                "UPDATE fraud_alerts SET status = ?, payload = ? WHERE alert_id = ?",
                (status, alert.model_dump_json(), alert_id),
            )
            return alert

    def clear_all(self) -> None:
        with self._lock, self._conn:
            self._conn.execute("DELETE FROM transactions")
            self._conn.execute("DELETE FROM fraud_alerts")


class DynamoDBRepository(StorageRepository):
    """AWS DynamoDB storage implementation for transactions and fraud alerts."""

    backend_name = "dynamodb"

    def __init__(
        self,
        region_name: str,
        transactions_table: str,
        alerts_table: str,
        endpoint_url: Optional[str] = None,
    ) -> None:
        kwargs: Dict[str, Any] = {"region_name": region_name}
        if endpoint_url:
            kwargs["endpoint_url"] = endpoint_url
        self._resource = boto3.resource("dynamodb", **kwargs)
        self._client = boto3.client("dynamodb", **kwargs)
        self.transactions_table_name = transactions_table
        self.alerts_table_name = alerts_table
        self._ensure_tables()
        self.tx_table = self._resource.Table(transactions_table)
        self.alerts_table = self._resource.Table(alerts_table)

    def _ensure_tables(self) -> None:
        existing = self._client.list_tables().get("TableNames", [])
        if self.transactions_table_name not in existing:
            self._client.create_table(
                TableName=self.transactions_table_name,
                KeySchema=[{"AttributeName": "transaction_id", "KeyType": "HASH"}],
                AttributeDefinitions=[
                    {"AttributeName": "transaction_id", "AttributeType": "S"},
                    {"AttributeName": "user_id_norm", "AttributeType": "S"},
                    {"AttributeName": "device_id_norm", "AttributeType": "S"},
                    {"AttributeName": "merchant_id_norm", "AttributeType": "S"},
                ],
                GlobalSecondaryIndexes=[
                    {
                        "IndexName": "user_id_index",
                        "KeySchema": [{"AttributeName": "user_id_norm", "KeyType": "HASH"}],
                        "Projection": {"ProjectionType": "ALL"},
                    },
                    {
                        "IndexName": "device_id_index",
                        "KeySchema": [{"AttributeName": "device_id_norm", "KeyType": "HASH"}],
                        "Projection": {"ProjectionType": "ALL"},
                    },
                    {
                        "IndexName": "merchant_id_index",
                        "KeySchema": [{"AttributeName": "merchant_id_norm", "KeyType": "HASH"}],
                        "Projection": {"ProjectionType": "ALL"},
                    },
                ],
                BillingMode="PAY_PER_REQUEST",
            )
            self._client.get_waiter("table_exists").wait(
                TableName=self.transactions_table_name
            )

        if self.alerts_table_name not in existing:
            self._client.create_table(
                TableName=self.alerts_table_name,
                KeySchema=[{"AttributeName": "alert_id", "KeyType": "HASH"}],
                AttributeDefinitions=[
                    {"AttributeName": "alert_id", "AttributeType": "S"}
                ],
                BillingMode="PAY_PER_REQUEST",
            )
            self._client.get_waiter("table_exists").wait(
                TableName=self.alerts_table_name
            )

    def save_transaction(self, analysis: TransactionAnalysis) -> None:
        item = _to_dynamo(analysis.model_dump(mode="json"))
        item["user_id_norm"] = analysis.user_id.strip().lower()
        item["device_id_norm"] = analysis.device_id.strip().lower()
        item["merchant_id_norm"] = analysis.merchant_id.strip().lower()
        self.tx_table.put_item(Item=item)

    def get_transaction(self, transaction_id: str) -> Optional[TransactionAnalysis]:
        resp = self.tx_table.get_item(Key={"transaction_id": transaction_id})
        item = resp.get("Item")
        if not item:
            return None
        return TransactionAnalysis.model_validate(_from_dynamo(item))

    def list_transactions(self, limit: int = 500) -> List[TransactionAnalysis]:
        items: List[Dict[str, Any]] = []
        resp = self.tx_table.scan()
        items.extend(resp.get("Items", []))
        while "LastEvaluatedKey" in resp and len(items) < limit:
            resp = self.tx_table.scan(ExclusiveStartKey=resp["LastEvaluatedKey"])
            items.extend(resp.get("Items", []))
        parsed = [TransactionAnalysis.model_validate(_from_dynamo(i)) for i in items]
        parsed.sort(key=lambda x: x.analyzed_at, reverse=True)
        return parsed[:limit]

    def _query_index(
        self, index_name: str, key_name: str, key_value: str
    ) -> List[TransactionAnalysis]:
        resp = self.tx_table.query(
            IndexName=index_name,
            KeyConditionExpression=boto3.dynamodb.conditions.Key(key_name).eq(
                key_value.strip().lower()
            ),
        )
        items = [
            TransactionAnalysis.model_validate(_from_dynamo(i))
            for i in resp.get("Items", [])
        ]
        items.sort(key=lambda x: x.transaction_timestamp)
        return items

    def get_user_history(self, user_id: str) -> List[TransactionAnalysis]:
        return self._query_index("user_id_index", "user_id_norm", user_id)

    def get_device_history(self, device_id: str) -> List[TransactionAnalysis]:
        return self._query_index("device_id_index", "device_id_norm", device_id)

    def get_merchant_history(self, merchant_id: str) -> List[TransactionAnalysis]:
        return self._query_index("merchant_id_index", "merchant_id_norm", merchant_id)

    def save_alert(self, alert: FraudAlert) -> None:
        item = _to_dynamo(alert.model_dump(mode="json"))
        self.alerts_table.put_item(Item=item)

    def list_alerts(self, limit: int = 200) -> List[FraudAlert]:
        resp = self.alerts_table.scan()
        items = [
            FraudAlert.model_validate(_from_dynamo(i))
            for i in resp.get("Items", [])
        ]
        items.sort(key=lambda x: x.created_at, reverse=True)
        return items[:limit]

    def update_alert_status(self, alert_id: str, status: str) -> Optional[FraudAlert]:
        resp = self.alerts_table.get_item(Key={"alert_id": alert_id})
        item = resp.get("Item")
        if not item:
            return None
        alert = FraudAlert.model_validate(_from_dynamo(item))
        alert.status = status
        self.save_alert(alert)
        return alert

    def clear_all(self) -> None:
        for t_item in self.list_transactions(limit=2000):
            self.tx_table.delete_item(Key={"transaction_id": t_item.transaction_id})
        for a_item in self.list_alerts(limit=2000):
            self.alerts_table.delete_item(Key={"alert_id": a_item.alert_id})


def create_repository() -> StorageRepository:
    """Instantiate DynamoDB when configured and reachable, else fallback to SQLite."""
    backend = settings.storage_backend
    has_aws_creds = bool(
        os.getenv("AWS_ACCESS_KEY_ID") and os.getenv("AWS_SECRET_ACCESS_KEY")
    )
    use_dynamo = backend == "dynamodb" or (
        backend == "auto" and (bool(settings.dynamodb_endpoint_url) or has_aws_creds)
    )

    if use_dynamo:
        try:
            return DynamoDBRepository(
                region_name=settings.aws_region,
                transactions_table=settings.dynamodb_transactions_table,
                alerts_table=settings.dynamodb_alerts_table,
                endpoint_url=settings.dynamodb_endpoint_url or None,
            )
        except (BotoCoreError, ClientError, Exception):
            if backend == "dynamodb":
                raise

    return SQLiteRepository(settings.sqlite_db_path)
