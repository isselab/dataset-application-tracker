from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.applications.router import router as applications_router # &line[Applications]
from app.database import init_db # &line[Database]


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db() # &line[Database]
    yield


app = FastAPI(title="Job Application Tracker", lifespan=lifespan)

app.include_router(applications_router) # &line[Applications]
