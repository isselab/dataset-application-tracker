from sqlalchemy import select
from sqlalchemy.orm import Session

from app.applications.models import Application
from app.applications.schemas import ApplicationCreate, ApplicationUpdate, salary_range_error


class InvalidApplicationError(ValueError):
    """Raised when a change would leave an application in an invalid state."""


# &begin[CreateApplication]
def create_application(db: Session, data: ApplicationCreate) -> Application:
    values = data.model_dump()
    if data.job_url is not None:
        values["job_url"] = str(data.job_url)
    application = Application(**values)
    db.add(application)
    db.commit()
    db.refresh(application)
    return application
# &end[CreateApplication]


# &begin[ListApplications]
def list_applications(db: Session) -> list[Application]:
    stmt = select(Application).order_by(Application.applied_date.desc(), Application.id.desc())
    return list(db.scalars(stmt))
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


# &begin[DeleteApplication]
def delete_application(db: Session, application: Application) -> None:
    db.delete(application)
    db.commit()
# &end[DeleteApplication]
