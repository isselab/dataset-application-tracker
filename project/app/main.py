from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.applications.router import router as applications_router # &line[Applications]
from app.contacts.router import router as contacts_router # &line[Contacts]
from app.contacts.router import links_router # &line[ContactLinks]
from app.database import init_db # &line[Database]
from app.interviews.router import router as interviews_router # &line[Interviews]
from app.interviews.router import upcoming_router # &line[UpcomingInterviews]
from app.reminders.router import router as reminders_router # &line[Reminders]
from app.reminders.router import due_router # &line[DueReminders]


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db() # &line[Database]
    yield


app = FastAPI(title="Job Application Tracker", lifespan=lifespan)

app.include_router(applications_router) # &line[Applications]
app.include_router(interviews_router) # &line[Interviews]
app.include_router(upcoming_router) # &line[UpcomingInterviews]
app.include_router(contacts_router) # &line[Contacts]
app.include_router(links_router) # &line[ContactLinks]
app.include_router(reminders_router) # &line[Reminders]
app.include_router(due_router) # &line[DueReminders]
