from sqlalchemy import select
from sqlalchemy.orm import Session

from app.applications.models import Application
from app.reminders.models import Reminder
from app.reminders.schemas import ReminderCreate # &line[AddReminder]
from app.reminders.schemas import ReminderUpdate # &line[UpdateReminder]


def get_reminder(db: Session, application: Application, reminder_id: int) -> Reminder | None:
    """Return the reminder only if it belongs to the given application."""
    stmt = select(Reminder).where(
        Reminder.id == reminder_id, Reminder.application_id == application.id
    )
    return db.scalars(stmt).one_or_none()


# &begin[AddReminder]
def add_reminder(db: Session, application: Application, data: ReminderCreate) -> Reminder:
    reminder = Reminder(application_id=application.id, **data.model_dump())
    db.add(reminder)
    db.commit()
    db.refresh(reminder)
    return reminder
# &end[AddReminder]


# &begin[ListReminders]
def list_reminders(db: Session, application: Application) -> list[Reminder]:
    """All reminders of an application, done ones included, earliest due date first."""
    stmt = (
        select(Reminder)
        .where(Reminder.application_id == application.id)
        .order_by(Reminder.due_date, Reminder.id)
    )
    return list(db.scalars(stmt))
# &end[ListReminders]


# &begin[UpdateReminder]
def update_reminder(db: Session, reminder: Reminder, data: ReminderUpdate) -> Reminder:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(reminder, field, value)
    db.commit()
    db.refresh(reminder)
    return reminder
# &end[UpdateReminder]


# &begin[DeleteReminder]
def delete_reminder(db: Session, reminder: Reminder) -> None:
    db.delete(reminder)
    db.commit()
# &end[DeleteReminder]
