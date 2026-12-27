from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator, model_validator

from app.applications.models import ApplicationState, WorkMode # &line[ApplicationState]

CURRENCY_PATTERN = r"^[A-Za-z]{3}$"


# &begin[Validation]
def salary_range_error(
    salary_min: int | None, salary_max: int | None, salary_currency: str | None
) -> str | None:
    """Return why a salary range is invalid, or None if it is valid."""
    has_salary = salary_min is not None or salary_max is not None
    if has_salary and salary_currency is None:
        return "salary_currency is required when a salary is given"
    if salary_min is not None and salary_max is not None and salary_min > salary_max:
        return "salary_min must not be greater than salary_max"
    return None


def check_not_in_future(value: date | None) -> date | None:
    """Reject dates after today; an application can't have been sent yet."""
    if value is not None and value > date.today():
        raise ValueError("applied_date cannot be in the future")
    return value
# &end[Validation]


# &begin[CreateApplication]
class ApplicationCreate(BaseModel):
    company: str = Field(min_length=1, max_length=200)
    position: str = Field(min_length=1, max_length=200)
    location: str | None = Field(default=None, max_length=200)
    work_mode: WorkMode | None = None
    job_url: HttpUrl | None = None
    source: str | None = Field(default=None, max_length=100)
    salary_min: int | None = Field(default=None, ge=0)
    salary_max: int | None = Field(default=None, ge=0)
    salary_currency: str | None = Field(default=None, pattern=CURRENCY_PATTERN)
    applied_date: date = Field(default_factory=date.today)
    notes: str | None = None

    @field_validator("salary_currency")
    @classmethod
    def uppercase_currency(cls, value: str | None) -> str | None:
        return value.upper() if value else value

    # &begin[Validation]
    @field_validator("applied_date")
    @classmethod
    def applied_date_not_in_future(cls, value: date) -> date:
        return check_not_in_future(value)
    # &end[Validation]

    @model_validator(mode="after")
    def check_salary_range(self) -> "ApplicationCreate":
        error = salary_range_error(self.salary_min, self.salary_max, self.salary_currency)
        if error:
            raise ValueError(error)
        return self
# &end[CreateApplication]


# &begin[UpdateApplication]
class ApplicationUpdate(BaseModel):
    """Partial update: only fields present in the request body are changed.

    Sending null clears an optional field; company, position and applied_date
    cannot be cleared.
    """

    company: str | None = Field(default=None, min_length=1, max_length=200)
    position: str | None = Field(default=None, min_length=1, max_length=200)
    location: str | None = Field(default=None, max_length=200)
    work_mode: WorkMode | None = None
    job_url: HttpUrl | None = None
    source: str | None = Field(default=None, max_length=100)
    salary_min: int | None = Field(default=None, ge=0)
    salary_max: int | None = Field(default=None, ge=0)
    salary_currency: str | None = Field(default=None, pattern=CURRENCY_PATTERN)
    applied_date: date | None = None
    notes: str | None = None

    @field_validator("salary_currency")
    @classmethod
    def uppercase_currency(cls, value: str | None) -> str | None:
        return value.upper() if value else value

    @field_validator("company", "position", "applied_date", mode="before")
    @classmethod
    def reject_null_for_required(cls, value, info):
        if value is None:
            raise ValueError(f"{info.field_name} cannot be null")
        return value

    # &begin[Validation]
    @field_validator("applied_date")
    @classmethod
    def applied_date_not_in_future(cls, value: date | None) -> date | None:
        return check_not_in_future(value)
    # &end[Validation]
# &end[UpdateApplication]


# &begin[ChangeState]
class ApplicationStateChange(BaseModel):
    state: ApplicationState
    note: str | None = None # &line[StateHistory]
# &end[ChangeState]


class ApplicationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    company: str
    position: str
    location: str | None
    work_mode: WorkMode | None
    job_url: str | None
    source: str | None
    salary_min: int | None
    salary_max: int | None
    salary_currency: str | None
    applied_date: date
    notes: str | None
    state: ApplicationState # &line[ApplicationState]
    created_at: datetime


# &begin[StateOverview]
class StateCount(BaseModel):
    state: ApplicationState
    count: int
# &end[StateOverview]


# &begin[StateHistory]
class StateChangeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    from_state: ApplicationState | None
    to_state: ApplicationState
    changed_at: datetime
    note: str | None
    undoes_id: int | None # &line[UndoStateChange]
# &end[StateHistory]


# &begin[UndoStateChange]
class StateUndo(BaseModel):
    note: str | None = None
# &end[UndoStateChange]
