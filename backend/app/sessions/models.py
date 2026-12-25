from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

from pydantic import BaseModel, Field


class SessionState(str, Enum):
    INTERVIEW = "interview"
    PLAN = "plan"
    PLAN_APPROVAL = "plan_approval"
    CODING = "coding"
    DIFF_APPROVAL = "diff_approval"
    COMMAND_EXECUTION = "command_execution"
    COMPLETED = "completed"
    FAILED = "failed"


class ProjectSession(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    project_name: str = "Nowy projekt"
    state: SessionState = SessionState.INTERVIEW
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )