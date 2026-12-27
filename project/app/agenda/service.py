from datetime import datetime
from datetime import time, timedelta # &line[LookAhead]

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.agenda.schemas import AgendaEntry, InterviewEntry, ReminderEntry
from app.applications.models import Application # &line[HideClosedApplications]
from app.applications.service import ALLOWED_TRANSITIONS # &line[HideClosedApplications]
from app.interviews.models import Interview
from app.reminders.models import Reminder

DEFAULT_DAYS_AHEAD = 7 # &line[LookAhead]

# &begin[HideClosedApplications]
# Every state that isn't final, i.e. not accepted, rejected or withdrawn.
OPEN_STATES = [state for state, next_states in ALLOWED_TRANSITIONS.items() if next_states]
# &end[HideClosedApplications]


def get_agenda(
    db: Session,
    days: int = DEFAULT_DAYS_AHEAD, # &line[LookAhead]
) -> list[AgendaEntry]:
    """Upcoming interviews and open reminders of all applications that aren't closed.

    Looks ahead from today through the day `days` days from now; 0 means only today.
    Overdue reminders are always included. Sorted by date; on the same day, reminders
    come before interviews.
    """
    # Interview times and due dates are both local, so compare with the local time.
    now = datetime.now()
    # &begin[LookAhead]
    last_day = now.date() + timedelta(days=days)
    # The last day counts in full, whatever the current time is.
    end = datetime.combine(last_day + timedelta(days=1), time.min)
    # &end[LookAhead]
    reminders = db.scalars(
        select(Reminder)
        .options(joinedload(Reminder.application))
        .where(Reminder.due_date <= last_day) # &line[LookAhead]
        .where(Reminder.done.is_(False)) # &line[MarkReminderDone]
        # &begin[HideClosedApplications]
        # Checks the current state, so undoing the final state brings the entries back.
        .where(Reminder.application.has(Application.state.in_(OPEN_STATES)))
        # &end[HideClosedApplications]
        .order_by(Reminder.due_date, Reminder.id)
    )
    interviews = db.scalars(
        select(Interview)
        .options(joinedload(Interview.application))
        .where(Interview.scheduled_at >= now)
        .where(Interview.scheduled_at < end) # &line[LookAhead]
        .where(Interview.application.has(Application.state.in_(OPEN_STATES))) # &line[HideClosedApplications]
        .order_by(Interview.scheduled_at, Interview.id)
    )
    entries = [
        *(ReminderEntry.model_validate(r) for r in reminders),
        *(InterviewEntry.model_validate(i) for i in interviews),
    ]
    # The sort is stable: within a day, reminders stay first and interviews stay in time order.
    return sorted(entries, key=lambda entry: entry.date)
