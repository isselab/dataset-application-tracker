from datetime import date
from typing import Annotated, Literal

from pydantic import AliasPath, BaseModel, Field, computed_field

from app.interviews.schemas import InterviewRead
from app.reminders.schemas import ReminderRead


class ApplicationInfo(BaseModel):
    """Identifies the application an agenda entry belongs to."""

    company: str = Field(validation_alias=AliasPath("application", "company"))
    position: str = Field(validation_alias=AliasPath("application", "position"))


# The field is called "kind" because interviews already have a "type" (phone, video, onsite).
class InterviewEntry(InterviewRead, ApplicationInfo):
    kind: Literal["interview"] = "interview"

    @computed_field
    @property
    def date(self) -> date:
        return self.scheduled_at.date()


class ReminderEntry(ReminderRead, ApplicationInfo):
    kind: Literal["reminder"] = "reminder"

    @computed_field
    @property
    def date(self) -> date:
        return self.due_date


AgendaEntry = Annotated[InterviewEntry | ReminderEntry, Field(discriminator="kind")]
