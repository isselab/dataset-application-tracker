from sqlalchemy import select
from sqlalchemy import func # &line[StateOverview]
from sqlalchemy.orm import Session

from app.applications.models import Application
from app.applications.models import ApplicationState # &line[ChangeState]
from app.applications.models import StateChange # &line[StateHistory]
from app.applications.schemas import ApplicationCreate, ApplicationUpdate, salary_range_error
from app.applications.schemas import StateCount # &line[StateOverview]


class InvalidApplicationError(ValueError):
    """Raised when a change would leave an application in an invalid state."""


# &begin[CreateApplication]
def create_application(db: Session, data: ApplicationCreate) -> Application:
    values = data.model_dump()
    if data.job_url is not None:
        values["job_url"] = str(data.job_url)
    application = Application(**values)
    # &begin[StateHistory]
    application.history.append(
        StateChange(from_state=None, to_state=ApplicationState.APPLIED)
    )
    # &end[StateHistory]
    db.add(application)
    db.commit()
    db.refresh(application)
    return application
# &end[CreateApplication]


# &begin[ListApplications]
def list_applications(
    db: Session,
    states: list[ApplicationState] | None = None, # &line[FilterByState]
    search: str | None = None, # &line[SearchApplications]
) -> list[Application]:
    stmt = select(Application).order_by(Application.applied_date.desc(), Application.id.desc())
    # &begin[FilterByState]
    if states:
        stmt = stmt.where(Application.state.in_(states))
    # &end[FilterByState]
    applications = list(db.scalars(stmt))
    # &begin[SearchApplications]
    # Matched in Python because SQLite only ignores case for ASCII letters ("müller" vs "MÜLLER").
    term = (search or "").strip().casefold()
    if term:
        applications = [
            a for a in applications if term in a.company.casefold() or term in a.position.casefold()
        ]
    # &end[SearchApplications]
    return applications
# &end[ListApplications]


def get_application(db: Session, application_id: int) -> Application | None:
    return db.get(Application, application_id)


# &begin[UpdateApplication]
def update_application(
    db: Session, application: Application, data: ApplicationUpdate
) -> Application:
    changes = data.model_dump(exclude_unset=True)
    if changes.get("job_url") is not None:
        changes["job_url"] = str(changes["job_url"])

    # Validate the salary range as it will be after the update, not just the patch.
    error = salary_range_error(
        changes.get("salary_min", application.salary_min),
        changes.get("salary_max", application.salary_max),
        changes.get("salary_currency", application.salary_currency),
    )
    if error:
        raise InvalidApplicationError(error)

    for field, value in changes.items():
        setattr(application, field, value)
    db.commit()
    db.refresh(application)
    return application
# &end[UpdateApplication]


# &begin[ChangeState]
_S = ApplicationState

# Which states an application may move to from each state. Moves only go forward
# (steps may be skipped, e.g. an offer straight after applying); accepted, rejected
# and withdrawn are final. Withdrawing from an offer means declining it.
ALLOWED_TRANSITIONS: dict[ApplicationState, frozenset[ApplicationState]] = {
    _S.APPLIED: frozenset({_S.SCREENING, _S.INTERVIEW, _S.OFFER, _S.REJECTED, _S.WITHDRAWN}),
    _S.SCREENING: frozenset({_S.INTERVIEW, _S.OFFER, _S.REJECTED, _S.WITHDRAWN}),
    _S.INTERVIEW: frozenset({_S.OFFER, _S.REJECTED, _S.WITHDRAWN}),
    _S.OFFER: frozenset({_S.ACCEPTED, _S.REJECTED, _S.WITHDRAWN}),
    _S.ACCEPTED: frozenset(),
    _S.REJECTED: frozenset(),
    _S.WITHDRAWN: frozenset(),
}


def allowed_next_states(state: ApplicationState) -> list[ApplicationState]:
    """States reachable from `state`, in the enum's progression order."""
    return [s for s in ApplicationState if s in ALLOWED_TRANSITIONS[state]]


class InvalidStateTransitionError(ValueError):
    """Raised when an application cannot move from its current state to the requested one."""

    def __init__(self, current: ApplicationState, requested: ApplicationState):
        self.current = current
        self.requested = requested
        self.allowed = allowed_next_states(current)
        if self.allowed:
            options = ", ".join(s.value for s in self.allowed)
            message = (
                f"Cannot change state from {current.value} to {requested.value}; "
                f"possible states from {current.value}: {options}"
            )
        else:
            message = (
                f"Cannot change state from {current.value} to {requested.value}; "
                f"{current.value} is a final state"
            )
        super().__init__(message)


def change_state(
    db: Session,
    application: Application,
    new_state: ApplicationState,
    note: str | None = None, # &line[StateHistory]
) -> Application:
    if new_state not in ALLOWED_TRANSITIONS[application.state]:
        raise InvalidStateTransitionError(application.state, new_state)
    # &begin[StateHistory]
    application.history.append(
        StateChange(from_state=application.state, to_state=new_state, note=note)
    )
    # &end[StateHistory]
    application.state = new_state
    db.commit()
    db.refresh(application)
    return application
# &end[ChangeState]


# &begin[StateHistory]
def get_state_history(db: Session, application: Application) -> list[StateChange]:
    stmt = (
        select(StateChange)
        .where(StateChange.application_id == application.id)
        .order_by(StateChange.changed_at, StateChange.id)
    )
    return list(db.scalars(stmt))
# &end[StateHistory]


# &begin[UndoStateChange]
class NothingToUndoError(ValueError):
    """Raised when an application has no state change left to undo."""


def undo_last_state_change(
    db: Session, application: Application, note: str | None = None
) -> Application:
    """Revert the most recent state change that is still in effect.

    The undo is itself recorded as a history entry pointing at the change it reverses,
    so repeated undos step back one change at a time. Transition rules don't apply:
    an undo may leave a final state. The creation entry can't be undone.
    """
    undone_ids = {e.undoes_id for e in application.history if e.undoes_id is not None}
    target = next(
        (
            e
            for e in reversed(application.history)
            if e.from_state is not None and e.undoes_id is None and e.id not in undone_ids
        ),
        None,
    )
    if target is None:
        raise NothingToUndoError(
            f"Nothing to undo; the application is still in its initial state {application.state.value}"
        )
    application.history.append(
        StateChange(
            from_state=application.state,
            to_state=target.from_state,
            note=note,
            undoes_id=target.id,
        )
    )
    application.state = target.from_state
    db.commit()
    db.refresh(application)
    return application
# &end[UndoStateChange]


# &begin[StateOverview]
def get_state_overview(db: Session) -> list[StateCount]:
    """Number of applications per state, in progression order, including states with none."""
    stmt = select(Application.state, func.count()).group_by(Application.state)
    counts = {state: count for state, count in db.execute(stmt)}
    return [StateCount(state=s, count=counts.get(s, 0)) for s in ApplicationState]
# &end[StateOverview]


# &begin[DeleteApplication]
def delete_application(db: Session, application: Application) -> None:
    db.delete(application)
    db.commit()
# &end[DeleteApplication]
