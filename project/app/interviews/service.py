from datetime import datetime # &line[UpcomingInterviews]

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.orm import joinedload # &line[UpcomingInterviews]

from app.applications.models import Application, ApplicationState
from app.applications.service import ALLOWED_TRANSITIONS
from app.applications.service import change_state # &line[MoveToInterviewState]
from app.interviews.models import Interview
from app.interviews.schemas import InterviewCreate, InterviewUpdate


def get_interview(db: Session, application: Application, interview_id: int) -> Interview | None:
    """Return the interview only if it belongs to the given application."""
    stmt = select(Interview).where(
        Interview.id == interview_id, Interview.application_id == application.id
    )
    return db.scalars(stmt).one_or_none()


# &begin[BlockClosedApplications]
class ApplicationClosedError(ValueError):
    """Raised when adding an interview to an application in a final state."""

    def __init__(self, state: ApplicationState):
        super().__init__(f"Cannot add an interview; the application is already {state.value}")
# &end[BlockClosedApplications]


# &begin[AddInterview]
def add_interview(db: Session, application: Application, data: InterviewCreate) -> Interview:
    # &begin[BlockClosedApplications]
    if not ALLOWED_TRANSITIONS[application.state]:
        raise ApplicationClosedError(application.state)
    # &end[BlockClosedApplications]
    interview = Interview(application_id=application.id, **data.model_dump())
    db.add(interview)
    # &begin[MoveToInterviewState]
    # Applies to the states before interview; an application with an offer stays there.
    # change_state commits, which saves the interview in the same transaction.
    if ApplicationState.INTERVIEW in ALLOWED_TRANSITIONS[application.state]:
        change_state(db, application, ApplicationState.INTERVIEW)
    # &end[MoveToInterviewState]
    db.commit()
    db.refresh(interview)
    return interview
# &end[AddInterview]


# &begin[ListInterviews]
def list_interviews(db: Session, application: Application) -> list[Interview]:
    stmt = (
        select(Interview)
        .where(Interview.application_id == application.id)
        .order_by(Interview.scheduled_at, Interview.id)
    )
    return list(db.scalars(stmt))
# &end[ListInterviews]


# &begin[UpcomingInterviews]
def list_upcoming_interviews(db: Session) -> list[Interview]:
    """Interviews of all applications that haven't started yet, soonest first."""
    stmt = (
        select(Interview)
        .options(joinedload(Interview.application))
        # scheduled_at is local wall-clock time, so compare with the local time.
        .where(Interview.scheduled_at >= datetime.now())
        .order_by(Interview.scheduled_at, Interview.id)
    )
    return list(db.scalars(stmt))
# &end[UpcomingInterviews]


# &begin[UpdateInterview]
def update_interview(db: Session, interview: Interview, data: InterviewUpdate) -> Interview:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(interview, field, value)
    db.commit()
    db.refresh(interview)
    return interview
# &end[UpdateInterview]


# &begin[DeleteInterview]
def delete_interview(db: Session, interview: Interview) -> None:
    db.delete(interview)
    db.commit()
# &end[DeleteInterview]
