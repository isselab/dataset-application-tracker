from fastapi import APIRouter, Depends, HTTPException, status
from fastapi import Response # &line[DeleteReminder]
from sqlalchemy.orm import Session

from app.applications.models import Application
from app.applications.router import get_application_or_404
from app.database import get_db
from app.reminders import service
from app.reminders.models import Reminder
from app.reminders.schemas import DueReminderRead # &line[DueReminders]
from app.reminders.schemas import ReminderCreate # &line[AddReminder]
from app.reminders.schemas import ReminderRead
from app.reminders.schemas import ReminderUpdate # &line[UpdateReminder]

router = APIRouter(prefix="/applications/{application_id}/reminders", tags=["reminders"])
# &begin[DueReminders]
# Separate router: this list isn't tied to a single application.
due_router = APIRouter(prefix="/reminders", tags=["reminders"])
# &end[DueReminders]


def get_reminder_or_404(
    reminder_id: int,
    application: Application = Depends(get_application_or_404),
    db: Session = Depends(get_db),
) -> Reminder:
    reminder = service.get_reminder(db, application, reminder_id)
    if reminder is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reminder not found")
    return reminder


# &begin[AddReminder]
@router.post("", response_model=ReminderRead, status_code=status.HTTP_201_CREATED)
def add_reminder(
    data: ReminderCreate,
    application: Application = Depends(get_application_or_404),
    db: Session = Depends(get_db),
):
    return service.add_reminder(db, application, data)
# &end[AddReminder]


# &begin[ListReminders]
@router.get("", response_model=list[ReminderRead])
def list_reminders(
    application: Application = Depends(get_application_or_404),
    db: Session = Depends(get_db),
):
    return service.list_reminders(db, application)
# &end[ListReminders]


# &begin[DueReminders]
@due_router.get("/due", response_model=list[DueReminderRead])
def list_due_reminders(db: Session = Depends(get_db)):
    return service.list_due_reminders(db)
# &end[DueReminders]


# &begin[UpdateReminder]
@router.patch("/{reminder_id}", response_model=ReminderRead)
def update_reminder(
    data: ReminderUpdate,
    reminder: Reminder = Depends(get_reminder_or_404),
    db: Session = Depends(get_db),
):
    return service.update_reminder(db, reminder, data)
# &end[UpdateReminder]


# &begin[DeleteReminder]
@router.delete("/{reminder_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_reminder(
    reminder: Reminder = Depends(get_reminder_or_404),
    db: Session = Depends(get_db),
):
    service.delete_reminder(db, reminder)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
# &end[DeleteReminder]
