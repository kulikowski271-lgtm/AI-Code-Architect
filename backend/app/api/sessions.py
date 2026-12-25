from fastapi import APIRouter, HTTPException, Response, status

from app.sessions.models import ProjectSession
from app.sessions.schemas import SessionCreate, SessionStateUpdate
from app.sessions.service import (
    SessionNotFoundError,
    SessionService,
)
from app.sessions.state_machine import InvalidTransitionError


router = APIRouter(prefix="/api/sessions", tags=["Sessions"])

session_service = SessionService()


@router.post(
    "",
    response_model=ProjectSession,
    status_code=status.HTTP_201_CREATED,
)
def create_session(request: SessionCreate):
    return session_service.create_session(request.project_name)


@router.get("", response_model=list[ProjectSession])
def list_sessions():
    return session_service.list_sessions()


@router.get("/{session_id}", response_model=ProjectSession)
def get_session(session_id: str):
    try:
        return session_service.get_session(session_id)
    except SessionNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error


@router.patch("/{session_id}/state", response_model=ProjectSession)
def change_session_state(
    session_id: str,
    request: SessionStateUpdate,
):
    try:
        return session_service.change_state(
            session_id,
            request.state,
        )
    except SessionNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except InvalidTransitionError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error


@router.delete(
    "/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_session(session_id: str):
    try:
        session_service.delete_session(session_id)
    except SessionNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error

    return Response(status_code=status.HTTP_204_NO_CONTENT)