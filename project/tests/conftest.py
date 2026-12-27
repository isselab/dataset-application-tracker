import os

# Keep the app's startup hook from creating a database file during tests.
os.environ.setdefault("DATABASE_URL", "sqlite://")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# &begin[CreateApplication]
@pytest.fixture
def make_application(client):
    """Create an application through the API and return its JSON body."""

    def _make(**overrides):
        payload = {"company": "Acme", "position": "Backend Engineer", **overrides}
        response = client.post("/applications", json=payload)
        assert response.status_code == 201, response.text
        return response.json()

    return _make
# &end[CreateApplication]


# &begin[AddInterview]
@pytest.fixture
def make_interview(client):
    """Add an interview to an application through the API and return its JSON body."""

    def _make(application, **overrides):
        payload = {"scheduled_at": "2027-01-15T14:30:00", "type": "video", **overrides}
        response = client.post(f"/applications/{application['id']}/interviews", json=payload)
        assert response.status_code == 201, response.text
        return response.json()

    return _make
# &end[AddInterview]


# &begin[AddReminder]
@pytest.fixture
def make_reminder(client):
    """Add a reminder to an application through the API and return its JSON body."""

    def _make(application, **overrides):
        payload = {"text": "Follow up", "due_date": "2027-01-15", **overrides}
        response = client.post(f"/applications/{application['id']}/reminders", json=payload)
        assert response.status_code == 201, response.text
        return response.json()

    return _make
# &end[AddReminder]
