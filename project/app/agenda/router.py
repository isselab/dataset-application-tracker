from fastapi import APIRouter, Depends
from fastapi import Query # &line[LookAhead]
from sqlalchemy.orm import Session

from app.agenda import service
from app.agenda.schemas import AgendaEntry
from app.database import get_db

router = APIRouter(prefix="/agenda", tags=["agenda"])


@router.get("", response_model=list[AgendaEntry])
def get_agenda(
    # &begin[LookAhead]
    days: int = Query(
        default=service.DEFAULT_DAYS_AHEAD,
        ge=0,
        le=3650,
        description="How many days ahead to look; 0 means only today. "
        "Overdue reminders are always included.",
    ),
    # &end[LookAhead]
    db: Session = Depends(get_db),
):
    return service.get_agenda(
        db,
        days=days, # &line[LookAhead]
    )
