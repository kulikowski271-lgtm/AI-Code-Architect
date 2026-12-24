import sqlite3
from datetime import datetime, timezone
from pathlib import Path


class UsageTracker:
    def __init__(self, db_path: str) -> None:
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(db_path, check_same_thread=False)
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS usage ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "created_at TEXT NOT NULL, "
            "role TEXT NOT NULL, "
            "provider TEXT NOT NULL, "
            "model TEXT NOT NULL, "
            "input_tokens INTEGER NOT NULL, "
            "output_tokens INTEGER NOT NULL, "
            "cost_usd REAL NOT NULL)"
        )
        self.connection.commit()

    @staticmethod
    def _month_start() -> str:
        now = datetime.now(timezone.utc)
        return now.strftime("%Y-%m-01")

    def record(
        self,
        role: str,
        provider: str,
        model: str,
        input_tokens: int,
        output_tokens: int,
        cost_usd: float,
    ) -> None:
        self.connection.execute(
            "INSERT INTO usage (created_at, role, provider, model, input_tokens, "
            "output_tokens, cost_usd) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                datetime.now(timezone.utc).isoformat(),
                role,
                provider,
                model,
                input_tokens,
                output_tokens,
                cost_usd,
            ),
        )
        self.connection.commit()

    def month_spend(self) -> float:
        row = self.connection.execute(
            "SELECT COALESCE(SUM(cost_usd), 0) FROM usage WHERE created_at >= ?",
            (self._month_start(),),
        ).fetchone()
        return float(row[0])

    def summary(self) -> dict:
        rows = self.connection.execute(
            "SELECT provider, COUNT(*), SUM(input_tokens), SUM(output_tokens), SUM(cost_usd) "
            "FROM usage WHERE created_at >= ? GROUP BY provider",
            (self._month_start(),),
        ).fetchall()
        return {
            "month_start": self._month_start(),
            "spent_usd": round(self.month_spend(), 6),
            "by_provider": [
                {
                    "provider": provider,
                    "requests": requests,
                    "input_tokens": input_tokens or 0,
                    "output_tokens": output_tokens or 0,
                    "cost_usd": round(cost or 0.0, 6),
                }
                for provider, requests, input_tokens, output_tokens, cost in rows
            ],
        }