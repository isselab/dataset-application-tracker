from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy import Column, ForeignKey, Table # &line[ContactLinks]
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.orm import relationship # &line[ContactLinks]

from app.applications.models import Application # &line[ContactLinks]
from app.database import Base

# &begin[ContactLinks]
# Which contacts belong to which applications. The primary key allows each pair only once.
application_contacts = Table(
    "application_contacts",
    Base.metadata,
    Column("application_id", ForeignKey("applications.id", ondelete="CASCADE"), primary_key=True),
    Column(
        "contact_id", ForeignKey("contacts.id", ondelete="CASCADE"), primary_key=True, index=True
    ),
)
# &end[ContactLinks]


class Contact(Base):
    __tablename__ = "contacts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    company: Mapped[str | None] = mapped_column(String(200))
    email: Mapped[str | None] = mapped_column(String(254))
    phone: Mapped[str | None] = mapped_column(String(50))
    # Free text, e.g. recruiter, interviewer or referrer.
    role: Mapped[str | None] = mapped_column(String(100))
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    # &begin[ContactLinks]
    # Needed so that deleting a contact also removes its links: SQLite doesn't enforce
    # foreign keys by default, so ondelete alone would leave them behind.
    applications: Mapped[list[Application]] = relationship(
        secondary=application_contacts,
        back_populates="contacts",
        # Newest first, like the list of all applications.
        order_by=[Application.applied_date.desc(), Application.id.desc()], # &line[ListContactApplications]
    )
    # &end[ContactLinks]
