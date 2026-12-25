from pydantic import BaseModel, Field

from app.sessions.models import SessionState


class SessionCreate(BaseModel):
    project_name: str = Field(
        default="Nowy projekt",
        min_length=1,
        max_length=100,
    )


class SessionStateUpdate(BaseModel):
    state: SessionState