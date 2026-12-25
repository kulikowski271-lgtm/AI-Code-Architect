from datetime import datetime, timezone

from app.config import settings
from app.sessions.models import ProjectSession, SessionState
from app.sessions.repository import SessionRepository
from app.sessions.state_machine import validate_transition


class SessionNotFoundError(Exception):
    pass


class SessionService:
    def __init__(
        self,
        repository: SessionRepository | None = None,
    ) -> None:
        self.repository = repository or SessionRepository(
            settings.usage_db_path
        )

    def create_session(
        self,
        project_name: str = "Nowy projekt",
    ) -> ProjectSession:
        session = ProjectSession(project_name=project_name)
        return self.repository.create(session)

    def get_session(self, session_id: str) -> ProjectSession:
        session = self.repository.get(session_id)

        if session is None:
            raise SessionNotFoundError(
                f"Nie znaleziono sesji: {session_id}"
            )

        return session

    def list_sessions(self) -> list[ProjectSession]:
        return self.repository.list_all()

    def change_state(
        self,
        session_id: str,
        new_state: SessionState,
    ) -> ProjectSession:
        session = self.get_session(session_id)

        validate_transition(session.state, new_state)

        updated_session = session.model_copy(
            update={
                "state": new_state,
                "updated_at": datetime.now(timezone.utc),
            }
        )

        return self.repository.update(updated_session)

    def delete_session(self, session_id: str) -> None:
        if not self.repository.delete(session_id):
            raise SessionNotFoundError(
                f"Nie znaleziono sesji: {session_id}"
            )