from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from pydantic import field_validator # &line[UpdateContact]

from app.applications.models import ApplicationState # &line[ListContactApplications]

# Surrounding whitespace is stripped, so a blank name is rejected and can't upset the sorting.
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
# Only a basic shape check (something@domain.tld), to catch typos.
Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    ),
]


# &begin[AddContact]
class ContactCreate(BaseModel):
    name: Name
    company: str | None = Field(default=None, max_length=200)
    email: Email | None = None
    phone: str | None = Field(default=None, max_length=50)
    role: str | None = Field(default=None, max_length=100)
    notes: str | None = None
# &end[AddContact]


# &begin[UpdateContact]
class ContactUpdate(BaseModel):
    """Partial update: only fields present in the request body are changed.

    Sending null clears an optional field; name cannot be cleared.
    """

    name: Name | None = None
    company: str | None = Field(default=None, max_length=200)
    email: Email | None = None
    phone: str | None = Field(default=None, max_length=50)
    role: str | None = Field(default=None, max_length=100)
    notes: str | None = None

    @field_validator("name", mode="before")
    @classmethod
    def reject_null_name(cls, value):
        if value is None:
            raise ValueError("name cannot be null")
        return value
# &end[UpdateContact]


class ContactRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    company: str | None
    email: str | None
    phone: str | None
    role: str | None
    notes: str | None
    created_at: datetime


# &begin[ListContactApplications]
class ContactApplicationRead(BaseModel):
    """The essentials of an application a contact belongs to."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    company: str
    position: str
    state: ApplicationState


class ContactDetailRead(ContactRead):
    """A single contact together with the applications they belong to."""

    applications: list[ContactApplicationRead]
# &end[ListContactApplications]
