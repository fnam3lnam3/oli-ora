"""Usage ledger (SQLite). Stores metadata only: never prompts or completions."""

from __future__ import annotations

import sqlite3
import threading
import time

SCHEMA = """
CREATE TABLE IF NOT EXISTS calls (
  ts REAL NOT NULL, key TEXT NOT NULL, tenant TEXT NOT NULL, route TEXT,
  requested_model TEXT, model TEXT, provider TEXT, status INTEGER,
  input_tokens INTEGER, output_tokens INTEGER, cache_read INTEGER, cache_write INTEGER,
  cost_usd REAL, latency_ms INTEGER, cache_ttl TEXT, gap_s REAL, task TEXT
);
CREATE INDEX IF NOT EXISTS calls_key_ts ON calls (key, ts);
"""


class Ledger:
    def __init__(self, path: str):
        self._lock = threading.Lock()
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.executescript(SCHEMA)

    def close(self) -> None:
        with self._lock:
            self._db.close()

    def record(self, **row) -> None:
        row.setdefault("ts", time.time())
        cols = ", ".join(row)
        marks = ", ".join("?" for _ in row)
        with self._lock:
            self._db.execute(f"INSERT INTO calls ({cols}) VALUES ({marks})", list(row.values()))
            self._db.commit()

    def spend(self, key: str, seconds: float) -> float:
        with self._lock:
            cur = self._db.execute(
                "SELECT COALESCE(SUM(cost_usd), 0) FROM calls WHERE key = ? AND ts >= ?",
                (key, time.time() - seconds),
            )
            return float(cur.fetchone()[0])

    def summary(self, *, key: str | None = None, hours: float = 24.0) -> list[dict]:
        where, args = "ts >= ?", [time.time() - hours * 3600]
        if key:
            where += " AND key = ?"
            args.append(key)
        sql = f"""
            SELECT key, tenant, model, COUNT(*) AS calls,
                   ROUND(SUM(cost_usd), 4) AS cost_usd,
                   SUM(input_tokens) AS input_tokens, SUM(output_tokens) AS output_tokens,
                   SUM(cache_read) AS cache_read, SUM(cache_write) AS cache_write,
                   SUM(CASE WHEN cache_read = 0 AND cache_write > 0 THEN 1 ELSE 0 END) AS cold_calls
            FROM calls WHERE {where} GROUP BY key, tenant, model ORDER BY cost_usd DESC"""
        with self._lock:
            cur = self._db.execute(sql, args)
            names = [d[0] for d in cur.description]
            rows = [dict(zip(names, r)) for r in cur.fetchall()]
        for r in rows:
            total = r["input_tokens"] or 0
            r["cache_hit_pct"] = round(100 * (r["cache_read"] or 0) / total, 1) if total else 0.0
            r["usd_per_hour"] = round((r["cost_usd"] or 0) / hours, 4)
        return rows
