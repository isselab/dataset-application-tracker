from datetime import date, datetime
from typing import Annotated

from pydantic import AliasPath, Field # &line[DueReminders]
from pydantic import BaseModel, ConfigDict, StringConstraints
from pydantic import field_validator # &line[UpdateReminder]

# Surrounding whitespace is stripped, so a blank text is rejected.
ReminderText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


# &begin[AddReminder]
class ReminderCreate(BaseModel):
    text: ReminderText
    due_date: date
# &end[AddReminder]


# &begin[UpdateReminder]
class ReminderUpdate(BaseModel):
    """Partial update: only fields present in the request body are changed.

    No field can be cleared, so null is rejected.
    """

    text: ReminderText | None = None
    due_date: date | None = None
    done: bool | None = None # &line[MarkReminderDone]

    @field_validator("*", mode="before")
    @classmethod
    def reject_null(cls, value, info):
        if value is None:
            raise ValueError(f"{info.field_name} cannot be null")
        return value
# &end[UpdateReminder]


class ReminderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    application_id: int
    text: str
    due_date: date
    done: bool # &line[MarkReminderDone]
    created_at: datetime


# &begin[DueReminders]
class DueReminderRead(ReminderRead):
    """A reminder together with the application it belongs to."""

    company: str = Field(validation_alias=AliasPath("application", "company"))
    position: str = Field(validation_alias=AliasPath("application", "position"))
# &end[DueReminders]
