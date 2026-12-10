"""SQLite-backed Repository for persisting Analysis, Decision, and Evaluation runs."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Literal, Optional

from app.config import PROJECT_ROOT

RecordType = Literal["analysis", "decision", "evaluation"]

DB_DIR = PROJECT_ROOT / "data"
DB_PATH = DB_DIR / "archpilot.db"


class HistoryRepository:
    """Lightweight, zero-dependency SQLite repository for persisting AI run results."""

    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS history_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    record_type TEXT NOT NULL,
                    title TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    model_used TEXT NOT NULL,
                    summary TEXT NOT NULL DEFAULT '',
                    request_json TEXT NOT NULL,
                    response_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_history_type_id ON history_records (record_type, id DESC)"
            )

    def save(
        self,
        record_type: RecordType,
        title: str,
        mode: str,
        model_used: str,
        summary: str,
        request_payload: dict[str, Any],
        response_payload: dict[str, Any],
    ) -> int:
        # Strip any user-provided api_key before persisting request metadata to disk
        safe_req = dict(request_payload)
        if isinstance(safe_req.get("llm_config"), dict):
            safe_cfg = dict(safe_req["llm_config"])
            safe_cfg.pop("api_key", None)
            safe_req["llm_config"] = safe_cfg

        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO history_records
                    (record_type, title, mode, model_used, summary, request_json, response_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record_type,
                    title[:120],
                    mode,
                    model_used[:120],
                    summary[:240],
                    json.dumps(safe_req, ensure_ascii=False),
                    json.dumps(response_payload, ensure_ascii=False),
                    created_at,
                ),
            )
            return int(cur.lastrowid)

    def list_records(
        self,
        record_type: Optional[str] = None,
        limit: int = 30,
    ) -> list[dict[str, Any]]:
        limit = max(1, min(100, limit))
        with self._connect() as conn:
            if record_type and record_type in ("analysis", "decision", "evaluation"):
                rows = conn.execute(
                    """
                    SELECT id, record_type, title, mode, model_used, summary, created_at
                    FROM history_records
                    WHERE record_type = ?
                    ORDER BY id DESC
                    LIMIT ?
                    """,
                    (record_type, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT id, record_type, title, mode, model_used, summary, created_at
                    FROM history_records
                    ORDER BY id DESC
                    LIMIT ?
                    """,
                    (limit,),
                ).fetchall()
        return [dict(r) for r in rows]

    def get_record(self, record_id: int) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT id, record_type, title, mode, model_used, summary,
                       request_json, response_json, created_at
                FROM history_records
                WHERE id = ?
                """,
                (record_id,),
            ).fetchone()
        if not row:
            return None
        return {
            "id": row["id"],
            "record_type": row["record_type"],
            "title": row["title"],
            "mode": row["mode"],
            "model_used": row["model_used"],
            "summary": row["summary"],
            "request": json.loads(row["request_json"]),
            "response": json.loads(row["response_json"]),
            "created_at": row["created_at"],
        }

    def get_latest_by_type(self) -> dict[str, Optional[dict[str, Any]]]:
        result: dict[str, Optional[dict[str, Any]]] = {
            "analysis": None,
            "decision": None,
            "evaluation": None,
        }
        with self._connect() as conn:
            for rtype in ("analysis", "decision", "evaluation"):
                row = conn.execute(
                    """
                    SELECT id FROM history_records
                    WHERE record_type = ?
                    ORDER BY id DESC
                    LIMIT 1
                    """,
                    (rtype,),
                ).fetchone()
                if row:
                    result[rtype] = self.get_record(int(row["id"]))
        return result

    def delete_record(self, record_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM history_records WHERE id = ?", (record_id,))
            return cur.rowcount > 0

    def clear_records(self, record_type: Optional[str] = None) -> int:
        with self._connect() as conn:
            if record_type and record_type in ("analysis", "decision", "evaluation"):
                cur = conn.execute("DELETE FROM history_records WHERE record_type = ?", (record_type,))
            else:
                cur = conn.execute("DELETE FROM history_records")
            return cur.rowcount

    def count(self) -> int:
        with self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM history_records").fetchone()
            return int(row["cnt"]) if row else 0


history_repo = HistoryRepository()
