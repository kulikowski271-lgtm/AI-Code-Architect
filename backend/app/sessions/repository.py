import sqlite3
from pathlib import Path

from app.sessions.models import ProjectSession


class SessionRepository:
    def __init__(self, db_path: str) -> None:
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)

        self.connection = sqlite3.connect(db_path)
        self.connection.row_factory = sqlite3.Row

        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                project_name TEXT NOT NULL,
                state TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        self.connection.commit()

    def create(self, session: ProjectSession) -> ProjectSession:
        self.connection.execute(
            """
            INSERT INTO sessions (
                id, project_name, state, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                session.id,
                session.project_name,
                session.state.value,
                session.created_at.isoformat(),
                session.updated_at.isoformat(),
            ),
        )
        self.connection.commit()
        return session

    def get(self, session_id: str) -> ProjectSession | None:
        row = self.connection.execute(
            "SELECT * FROM sessions WHERE id = ?",
            (session_id,),
        ).fetchone()

        if row is None:
            return None

        return ProjectSession(
            id=row["id"],
            project_name=row["project_name"],
            state=row["state"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def update(self, session: ProjectSession) -> ProjectSession:
        cursor = self.connection.execute(
            """
            UPDATE sessions
            SET project_name = ?, state = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                session.project_name,
                session.state.value,
                session.updated_at.isoformat(),
                session.id,
            ),
        )
        self.connection.commit()

        if cursor.rowcount == 0:
            raise KeyError(f"Nie znaleziono sesji: {session.id}")

        return session

    def list_all(self) -> list[ProjectSession]:
        rows = self.connection.execute(
            "SELECT * FROM sessions ORDER BY created_at DESC"
        ).fetchall()

        return [
            ProjectSession(
                id=row["id"],
                project_name=row["project_name"],
                state=row["state"],
                created_at=row["created_at"],
                updated_at=row["updated_at"],
            )
            for row in rows
        ]

    def delete(self, session_id: str) -> bool:
        cursor = self.connection.execute(
            "DELETE FROM sessions WHERE id = ?",
            (session_id,),
        )
        self.connection.commit()
        return cursor.rowcount > 0

    def close(self) -> None:
        self.connection.close()