import enum
from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.applications.models import Application
from app.database import Base


class InterviewType(str, enum.Enum):
    PHONE = "phone"
    VIDEO = "video"
    ONSITE = "onsite"


class Interview(Base):
    __tablename__ = "interviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), index=True
    )
    # Local wall-clock time, without a time zone.
    scheduled_at: Mapped[datetime] = mapped_column(DateTime)
    type: Mapped[InterviewType] = mapped_column(
        Enum(InterviewType, values_callable=lambda e: [m.value for m in e], native_enum=False)
    )
    # Free text: an address, a room or a meeting link.
    location: Mapped[str | None] = mapped_column(String(2048))
    interviewer: Mapped[str | None] = mapped_column(String(200))
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    application: Mapped[Application] = relationship(back_populates="interviews")
