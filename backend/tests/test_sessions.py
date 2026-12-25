import pytest

from app.sessions import (
    InvalidTransitionError,
    ProjectSession,
    SessionNotFoundError,
    SessionRepository,
    SessionService,
    SessionState,
)


@pytest.fixture
def service():
    repository = SessionRepository(":memory:")
    yield SessionService(repository)
    repository.close()


def test_create_session(service):
    session = service.create_session("Moj projekt")

    assert isinstance(session, ProjectSession)
    assert session.project_name == "Moj projekt"
    assert session.state == SessionState.INTERVIEW
    assert session.id


def test_sessions_have_unique_ids(service):
    first = service.create_session()
    second = service.create_session()

    assert first.id != second.id


def test_get_session(service):
    created = service.create_session()

    session = service.get_session(created.id)

    assert session.id == created.id


def test_valid_state_transition(service):
    session = service.create_session()

    updated = service.change_state(
        session.id,
        SessionState.PLAN,
    )

    assert updated.state == SessionState.PLAN


def test_invalid_state_transition(service):
    session = service.create_session()

    with pytest.raises(InvalidTransitionError):
        service.change_state(
            session.id,
            SessionState.CODING,
        )


def test_completed_session_cannot_continue(service):
    session = service.create_session()

    service.change_state(session.id, SessionState.PLAN)
    service.change_state(session.id, SessionState.PLAN_APPROVAL)
    service.change_state(session.id, SessionState.CODING)
    service.change_state(session.id, SessionState.DIFF_APPROVAL)
    service.change_state(session.id, SessionState.COMMAND_EXECUTION)

    completed = service.change_state(
        session.id,
        SessionState.COMPLETED,
    )

    assert completed.state == SessionState.COMPLETED

    with pytest.raises(InvalidTransitionError):
        service.change_state(
            session.id,
            SessionState.CODING,
        )


def test_missing_session(service):
    with pytest.raises(SessionNotFoundError):
        service.get_session("nieistniejace-id")


def test_list_sessions(service):
    service.create_session("Projekt A")
    service.create_session("Projekt B")

    sessions = service.list_sessions()

    assert len(sessions) == 2


def test_delete_session(service):
    session = service.create_session()

    service.delete_session(session.id)

    with pytest.raises(SessionNotFoundError):
        service.get_session(session.id)