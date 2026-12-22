from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.applications import service
from app.applications.models import Application
from app.applications.schemas import ApplicationCreate, ApplicationRead, ApplicationUpdate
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
def list_applications(db: Session = Depends(get_db)):
    return service.list_applications(db)
# &end[ListApplications]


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


# &begin[DeleteApplication]
@router.delete("/{application_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_application(
    application: Application = Depends(get_application_or_404),
    db: Session = Depends(get_db),
):
    service.delete_application(db, application)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
# &end[DeleteApplication]
