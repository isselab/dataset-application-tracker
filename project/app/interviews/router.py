from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.applications.models import Application
from app.applications.router import get_application_or_404
from app.database import get_db
from app.interviews import service
from app.interviews.models import Interview
from app.interviews.schemas import InterviewCreate, InterviewRead, InterviewUpdate
from app.interviews.schemas import UpcomingInterviewRead # &line[UpcomingInterviews]

router = APIRouter(prefix="/applications/{application_id}/interviews", tags=["interviews"])
# &begin[UpcomingInterviews]
# Separate router: this list isn't tied to a single application.
upcoming_router = APIRouter(prefix="/interviews", tags=["interviews"])
# &end[UpcomingInterviews]


def get_interview_or_404(
    interview_id: int,
    application: Application = Depends(get_application_or_404),
    db: Session = Depends(get_db),
) -> Interview:
    interview = service.get_interview(db, application, interview_id)
    if interview is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview not found")
    return interview


# &begin[AddInterview]
@router.post("", response_model=InterviewRead, status_code=status.HTTP_201_CREATED)
def add_interview(
    data: InterviewCreate,
    application: Application = Depends(get_application_or_404),
    db: Session = Depends(get_db),
):
    # &begin[BlockClosedApplications]
    try:
        return service.add_interview(db, application, data)
    except service.ApplicationClosedError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"message": str(exc), "current_state": application.state.value},
        ) from exc
    # &end[BlockClosedApplications]
# &end[AddInterview]


# &begin[ListInterviews]
@router.get("", response_model=list[InterviewRead])
def list_interviews(
    application: Application = Depends(get_application_or_404),
    db: Session = Depends(get_db),
):
    return service.list_interviews(db, application)
# &end[ListInterviews]


# &begin[UpcomingInterviews]
@upcoming_router.get("/upcoming", response_model=list[UpcomingInterviewRead])
def list_upcoming_interviews(db: Session = Depends(get_db)):
    return service.list_upcoming_interviews(db)
# &end[UpcomingInterviews]


# &begin[UpdateInterview]
@router.patch("/{interview_id}", response_model=InterviewRead)
def update_interview(
    data: InterviewUpdate,
    interview: Interview = Depends(get_interview_or_404),
    db: Session = Depends(get_db),
):
    return service.update_interview(db, interview, data)
# &end[UpdateInterview]


# &begin[DeleteInterview]
@router.delete("/{interview_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_interview(
    interview: Interview = Depends(get_interview_or_404),
    db: Session = Depends(get_db),
):
    service.delete_interview(db, interview)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
# &end[DeleteInterview]
