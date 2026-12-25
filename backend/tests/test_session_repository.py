from app.sessions import SessionRepository, SessionService, SessionState


def test_session_persistence(tmp_path):
    db_path = str(tmp_path / "sessions.db")

    first_repository = SessionRepository(db_path)
    first_service = SessionService(first_repository)

    created = first_service.create_session("Test trwałości")
    first_repository.close()

    second_repository = SessionRepository(db_path)
    second_service = SessionService(second_repository)

    restored = second_service.get_session(created.id)

    assert restored.id == created.id
    assert restored.project_name == "Test trwałości"
    assert restored.state == SessionState.INTERVIEW

    second_repository.close()