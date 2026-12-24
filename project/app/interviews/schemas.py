from datetime import date, datetime
from typing import Annotated

from pydantic import AliasPath # &line[UpcomingInterviews]
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, NaiveDatetime, field_validator

from app.interviews.models import InterviewType


def require_time(value):
    """Reject bare dates, which would otherwise silently become midnight."""
    if isinstance(value, str):
        try:
            date.fromisoformat(value.strip())
        except ValueError:
            return value
        raise ValueError("scheduled_at must include a time, e.g. 2026-01-15T14:30")
    return value


# Local wall-clock time. Values with a UTC offset are rejected: SQLite would drop
# the offset, storing the wrong time and breaking the chronological order.
ScheduledAt = Annotated[NaiveDatetime, BeforeValidator(require_time)]


# &begin[AddInterview]
class InterviewCreate(BaseModel):
    scheduled_at: ScheduledAt
    type: InterviewType
    location: str | None = Field(default=None, max_length=2048)
    interviewer: str | None = Field(default=None, max_length=200)
    notes: str | None = None
# &end[AddInterview]


# &begin[UpdateInterview]
class InterviewUpdate(BaseModel):
    """Partial update: only fields present in the request body are changed.

    Sending null clears an optional field; scheduled_at and type cannot be cleared.
    """

    scheduled_at: ScheduledAt | None = None
    type: InterviewType | None = None
    location: str | None = Field(default=None, max_length=2048)
    interviewer: str | None = Field(default=None, max_length=200)
    notes: str | None = None

    @field_validator("scheduled_at", "type", mode="before")
    @classmethod
    def reject_null_for_required(cls, value, info):
        if value is None:
            raise ValueError(f"{info.field_name} cannot be null")
        return value
# &end[UpdateInterview]


class InterviewRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    application_id: int
    scheduled_at: datetime
    type: InterviewType
    location: str | None
    interviewer: str | None
    notes: str | None
    created_at: datetime


# &begin[UpcomingInterviews]
class UpcomingInterviewRead(InterviewRead):
    """An interview together with the application it belongs to."""

    company: str = Field(validation_alias=AliasPath("application", "company"))
    position: str = Field(validation_alias=AliasPath("application", "position"))
# &end[UpcomingInterviews]
