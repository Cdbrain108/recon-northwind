import json
import sqlite3
from contextlib import closing
from pathlib import Path

from .models import Trace, TraceSummary


class TraceStore:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with closing(sqlite3.connect(path)) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute("""
                CREATE TABLE IF NOT EXISTS traces (
                    id TEXT PRIMARY KEY, created_at TEXT NOT NULL, action TEXT NOT NULL,
                    summary TEXT NOT NULL, body TEXT NOT NULL
                )
            """)
            if connection.execute("PRAGMA user_version").fetchone()[0] == 0:
                self._redact_existing_requests(connection)

    @staticmethod
    def _redact_existing_requests(connection: sqlite3.Connection) -> None:
        connection.execute("PRAGMA secure_delete = ON")
        rows = connection.execute("SELECT id, body FROM traces").fetchall()
        for trace_id, body in rows:
            record = json.loads(body)
            request = record.get("request")
            if not request:
                continue
            redacted = Trace.model_validate(record).request
            if redacted != request:
                record["request"] = redacted
                connection.execute("UPDATE traces SET body = ? WHERE id = ?", (json.dumps(record), trace_id))
        connection.execute("PRAGMA user_version = 1")

    def add(self, trace: Trace) -> None:
        with closing(sqlite3.connect(self.path)) as connection, connection:
            connection.execute(
                "INSERT INTO traces VALUES (?, ?, ?, ?, ?)",
                (trace.id, trace.created_at, trace.action, trace.summary, trace.model_dump_json()),
            )

    def recent(self, limit: int) -> list[TraceSummary]:
        with closing(sqlite3.connect(self.path)) as connection:
            rows = connection.execute(
                "SELECT body FROM traces ORDER BY rowid DESC LIMIT ?", (limit,),
            ).fetchall()
        return [TraceSummary.model_validate_json(row[0]) for row in rows]

    def read(self, trace_id: str) -> Trace | None:
        with closing(sqlite3.connect(self.path)) as connection:
            row = connection.execute("SELECT body FROM traces WHERE id = ?", (trace_id,)).fetchone()
        return Trace.model_validate_json(row[0]) if row else None
