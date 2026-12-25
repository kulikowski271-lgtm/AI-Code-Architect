from datetime import datetime, timezone

from app.sessions.models import ProjectSession, SessionState
from app.sessions.state_machine import validate_transition


class SessionNotFoundError(Exception):
    pass


class SessionService:
    def __init__(self) -> None:
        self.sessions: dict[str, ProjectSession] = {}

    def create_session(
        self,
        project_name: str = "Nowy projekt",
    ) -> ProjectSession:
        session = ProjectSession(project_name=project_name)
        self.sessions[session.id] = session
        return session

    def get_session(self, session_id: str) -> ProjectSession:
        session = self.sessions.get(session_id)

        if session is None:
            raise SessionNotFoundError(
                f"Nie znaleziono sesji: {session_id}"
            )

        return session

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

        self.sessions[session_id] = updated_session
        return updated_session