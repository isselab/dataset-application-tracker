from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi import Query # &line[ListApplications]
from sqlalchemy.orm import Session

from app.applications import service
from app.applications.models import Application
from app.applications.models import ApplicationState # &line[FilterByState]
from app.applications.schemas import ApplicationCreate, ApplicationRead, ApplicationUpdate
from app.applications.schemas import ApplicationStateChange # &line[ChangeState]
from app.applications.schemas import StateChangeRead # &line[StateHistory]
from app.applications.schemas import StateCount # &line[StateOverview]
from app.applications.schemas import StateUndo # &line[UndoStateChange]
from app.database import get_db

router = APIRouter(prefix="/applications", tags=["applications"])


def get_application_or_404(application_id: int, db: Session = Depends(get_db)) -> Application:
    application = service.get_application(db, application_id)
    if application is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")
    return application


# &begin[CreateApplication]
@router.post("", response_model=ApplicationRead, status_code=status.HTTP_201_CREATED)
def create_application(data: ApplicationCreate, db: Session = Depends(get_db)):
    return service.create_application(db, data)
# &end[CreateApplication]


# &begin[ListApplications]
@router.get("", response_model=list[ApplicationRead])
def list_applications(
    # &begin[FilterByState]
    state: list[ApplicationState] | None = Query(
        default=None,
        description="Only applications in this state; repeat the parameter for several states.",
    ),
    # &end[FilterByState]
    # &begin[SearchApplications]
    search: str | None = Query(
        default=None,
        description="Only applications whose company or position contains this text, ignoring case.",
    ),
    # &end[SearchApplications]
    db: Session = Depends(get_db),
):
    return service.list_applications(
        db,
        states=state, # &line[FilterByState]
        search=search, # &line[SearchApplications]
    )
# &end[ListApplications]


# &begin[StateOverview]
# Must stay above /{application_id}, which would otherwise match "overview" as an id.
@router.get("/overview", response_model=list[StateCount])
def get_state_overview(db: Session = Depends(get_db)):
    return service.get_state_overview(db)
# &end[StateOverview]


# &begin[GetApplication]
@router.get("/{application_id}", response_model=ApplicationRead)
def get_application(application: Application = Depends(get_application_or_404)):
    return application
# &end[GetApplication]


# &begin[UpdateApplication]
@router.patch("/{application_id}", response_model=ApplicationRead)
def update_application(
    data: ApplicationUpdate,
    application: Application = Depends(get_application_or_404),
    db: Session = Depends(get_db),
):
    try:
        return service.update_application(db, application, data)
    except service.InvalidApplicationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc
# &end[UpdateApplication]


# &begin[ChangeState]
@router.put("/{application_id}/state", response_model=ApplicationRead)
def change_application_state(
    data: ApplicationStateChange,
    application: Application = Depends(get_application_or_404),
    db: Session = Depends(get_db),
):
    try:
        return service.change_state(db, application, data.state, data.note)  # &line[StateHistory]
    except service.InvalidStateTransitionError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "message": str(exc),
                "current_state": exc.current.value,
                "allowed_states": [s.value for s in exc.allowed],
            },
        ) from exc
# &end[ChangeState]


# &begin[StateHistory]
@router.get("/{application_id}/history", response_model=list[StateChangeRead])
def get_state_history(
    application: Application = Depends(get_application_or_404),
    db: Session = Depends(get_db),
):
    return service.get_state_history(db, application)
# &end[StateHistory]


# &begin[UndoStateChange]
@router.post("/{application_id}/state/undo", response_model=ApplicationRead)
def undo_state_change(
    data: StateUndo | None = None,
    application: Application = Depends(get_application_or_404),
    db: Session = Depends(get_db),
):
    try:
        return service.undo_last_state_change(db, application, data.note if data else None)
    except service.NothingToUndoError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"message": str(exc), "current_state": application.state.value},
        ) from exc
# &end[UndoStateChange]


# &begin[DeleteApplication]
@router.delete("/{application_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_application(
    application: Application = Depends(get_application_or_404),
    db: Session = Depends(get_db),
):
    service.delete_application(db, application)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
# &end[DeleteApplication]
