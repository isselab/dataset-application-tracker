import enum
from datetime import date, datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import Date, DateTime, Enum, Integer, String, Text
from sqlalchemy import ForeignKey # &line[StateHistory]
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.contacts.models import Contact # &line[ContactLinks]
    from app.interviews.models import Interview # &line[Interviews]
    from app.reminders.models import Reminder # &line[Reminders]


class WorkMode(str, enum.Enum):
    ONSITE = "onsite"
    HYBRID = "hybrid"
    REMOTE = "remote"


# &begin[ApplicationState]
class ApplicationState(str, enum.Enum):
    """Where an application stands. Declaration order is the usual progression."""

    APPLIED = "applied"
    SCREENING = "screening"
    INTERVIEW = "interview"
    OFFER = "offer"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"
# &end[ApplicationState]


class Application(Base):
    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company: Mapped[str] = mapped_column(String(200))
    position: Mapped[str] = mapped_column(String(200))
    location: Mapped[str | None] = mapped_column(String(200))
    work_mode: Mapped[WorkMode | None] = mapped_column(
        Enum(WorkMode, values_callable=lambda e: [m.value for m in e], native_enum=False)
    )
    job_url: Mapped[str | None] = mapped_column(String(2048))
    source: Mapped[str | None] = mapped_column(String(100))
    salary_min: Mapped[int | None] = mapped_column(Integer)
    salary_max: Mapped[int | None] = mapped_column(Integer)
    salary_currency: Mapped[str | None] = mapped_column(String(3))
    applied_date: Mapped[date] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)
    # &begin[ApplicationState]
    state: Mapped[ApplicationState] = mapped_column(
        Enum(ApplicationState, values_callable=lambda e: [m.value for m in e], native_enum=False),
        default=ApplicationState.APPLIED,
    )
    # &end[ApplicationState]
    # &begin[StateHistory]
    # Deleting an application deletes its history; SQLite can reuse a deleted row's id,
    # so orphaned entries would otherwise show up in a new application's history.
    history: Mapped[list["StateChange"]] = relationship(
        back_populates="application",
        cascade="all, delete-orphan",
        order_by="(StateChange.changed_at, StateChange.id)",
    )
    # &end[StateHistory]
    # &begin[Interviews]
    # Like the history, interviews are deleted together with their application.
    interviews: Mapped[list["Interview"]] = relationship(
        back_populates="application", cascade="all, delete-orphan"
    )
    # &end[Interviews]
    # &begin[Reminders]
    # Reminders are deleted together with their application, too.
    reminders: Mapped[list["Reminder"]] = relationship(
        back_populates="application", cascade="all, delete-orphan"
    )
    # &end[Reminders]
    # &begin[ContactLinks]
    # No delete cascade: deleting an application removes its links but keeps the contacts.
    contacts: Mapped[list["Contact"]] = relationship(
        secondary="application_contacts", back_populates="applications"
    )
    # &end[ContactLinks]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


# &begin[StateHistory]
def _state_enum() -> Enum:
    return Enum(ApplicationState, values_callable=lambda e: [m.value for m in e], native_enum=False)


class StateChange(Base):
    """One entry in an application's state history. from_state is None for the creation entry."""

    __tablename__ = "state_changes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), index=True
    )
    from_state: Mapped[ApplicationState | None] = mapped_column(_state_enum())
    to_state: Mapped[ApplicationState] = mapped_column(_state_enum())
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    note: Mapped[str | None] = mapped_column(Text)
    # &begin[UndoStateChange]
    # Set on undo entries: the id of the entry whose change this one reverses.
    undoes_id: Mapped[int | None] = mapped_column(ForeignKey("state_changes.id"))
    # &end[UndoStateChange]

    application: Mapped[Application] = relationship(back_populates="history")
# &end[StateHistory]
