from datetime import datetime, timedelta # &line[UpcomingInterviews]

import pytest


def interviews_url(application):
    return f"/applications/{application['id']}/interviews"


@pytest.fixture
def make_interview(client):
    """Add an interview to an application through the API and return its JSON body."""

    def _make(application, **overrides):
        payload = {"scheduled_at": "2027-01-15T14:30:00", "type": "video", **overrides}
        response = client.post(interviews_url(application), json=payload)
        assert response.status_code == 201, response.text
        return response.json()

    return _make


# &begin[AddInterview]
def test_add_interview_with_all_fields(client, make_application):
    application = make_application()
    payload = {
        "scheduled_at": "2027-01-15T14:30:00",
        "type": "video",
        "location": "https://meet.example/abc",
        "interviewer": "Sam Doe",
        "notes": "Prepare system design",
    }
    response = client.post(interviews_url(application), json=payload)

    assert response.status_code == 201
    body = response.json()
    assert body["application_id"] == application["id"]
    assert {key: body[key] for key in payload} == payload


@pytest.mark.parametrize("interview_type", ["phone", "video", "onsite"])
def test_add_interview_optional_fields_default_to_null(
    make_application, make_interview, interview_type
):
    body = make_interview(make_application(), type=interview_type)

    assert body["type"] == interview_type
    assert body["location"] is None
    assert body["interviewer"] is None
    assert body["notes"] is None


@pytest.mark.parametrize(
    "payload",
    [
        {"type": "phone"},
        {"scheduled_at": "2027-01-15T14:30:00"},
        {"scheduled_at": "2027-01-15T14:30:00", "type": "lunch"},
        {"scheduled_at": "soon", "type": "phone"},
        {"scheduled_at": "2027-01-15", "type": "phone"},
        {"scheduled_at": "2027-01-15T14:30:00+02:00", "type": "phone"},
    ],
    ids=["no-datetime", "no-type", "unknown-type", "not-a-datetime", "no-time", "utc-offset"],
)
def test_add_interview_rejects_invalid_input(client, make_application, payload):
    application = make_application()
    assert client.post(interviews_url(application), json=payload).status_code == 422
    assert client.get(interviews_url(application)).json() == []


def test_add_interview_missing_application_returns_404(client):
    payload = {"scheduled_at": "2027-01-15T14:30:00", "type": "phone"}
    assert client.post("/applications/999/interviews", json=payload).status_code == 404


# &begin[MoveToInterviewState]
def move(client, application, *states):
    for state in states:
        response = client.put(f"/applications/{application['id']}/state", json={"state": state})
        assert response.status_code == 200, response.text


def current_state(client, application):
    return client.get(f"/applications/{application['id']}").json()["state"]


def state_history(client, application):
    entries = client.get(f"/applications/{application['id']}/history").json()
    return [entry["to_state"] for entry in entries]


@pytest.mark.parametrize("earlier_states", [[], ["screening"]], ids=["applied", "screening"])
def test_add_interview_moves_application_to_interview(
    client, make_application, make_interview, earlier_states
):
    application = make_application()
    move(client, application, *earlier_states)

    interview = make_interview(application)

    assert current_state(client, application) == "interview"
    assert state_history(client, application) == ["applied", *earlier_states, "interview"]
    assert client.get(interviews_url(application)).json() == [interview]


def test_further_interviews_do_not_change_state_again(client, make_application, make_interview):
    application = make_application()
    make_interview(application)
    make_interview(application)

    assert state_history(client, application) == ["applied", "interview"]


def test_add_interview_keeps_offer_state(client, make_application, make_interview):
    application = make_application()
    move(client, application, "offer")
    make_interview(application)

    assert current_state(client, application) == "offer"
    assert state_history(client, application) == ["applied", "offer"]


def test_rejected_interview_input_does_not_change_state(client, make_application):
    application = make_application()
    client.post(interviews_url(application), json={"type": "phone"})

    assert state_history(client, application) == ["applied"]


def test_automatic_move_can_be_undone(client, make_application, make_interview):
    application = make_application()
    interview = make_interview(application)

    assert client.post(f"/applications/{application['id']}/state/undo").status_code == 200
    assert current_state(client, application) == "applied"
    assert client.get(interviews_url(application)).json() == [interview]
# &end[MoveToInterviewState]


# &begin[BlockClosedApplications]
@pytest.mark.parametrize(
    "states", [["offer", "accepted"], ["rejected"], ["withdrawn"]], ids=lambda s: s[-1]
)
def test_cannot_add_interview_to_closed_application(client, make_application, states):
    application = make_application()
    move(client, application, *states)
    payload = {"scheduled_at": "2027-01-15T14:30:00", "type": "phone"}

    response = client.post(interviews_url(application), json=payload)

    assert response.status_code == 409
    assert response.json()["detail"]["current_state"] == states[-1]
    assert client.get(interviews_url(application)).json() == []
    assert state_history(client, application) == ["applied", *states]


def test_existing_interviews_of_closed_application_stay_editable(
    client, make_application, make_interview
):
    application = make_application()
    url = f"{interviews_url(application)}/{make_interview(application)['id']}"
    move(client, application, "rejected")

    assert client.patch(url, json={"notes": "Went badly"}).status_code == 200
    assert client.delete(url).status_code == 204
# &end[BlockClosedApplications]
# &end[AddInterview]


# &begin[ListInterviews]
def test_list_interviews_earliest_first(client, make_application, make_interview):
    application = make_application()
    for scheduled_at in ("2027-02-01T09:00:00", "2027-01-15T14:30:00", "2027-01-15T10:00:00"):
        make_interview(application, scheduled_at=scheduled_at)

    response = client.get(interviews_url(application))

    assert response.status_code == 200
    assert [i["scheduled_at"] for i in response.json()] == [
        "2027-01-15T10:00:00",
        "2027-01-15T14:30:00",
        "2027-02-01T09:00:00",
    ]


def test_list_interviews_is_per_application(client, make_application, make_interview):
    first, second = make_application(), make_application()
    interview = make_interview(first)

    assert client.get(interviews_url(first)).json() == [interview]
    assert client.get(interviews_url(second)).json() == []


def test_list_interviews_missing_application_returns_404(client):
    assert client.get("/applications/999/interviews").status_code == 404
# &end[ListInterviews]


# &begin[UpcomingInterviews]
def from_now(**delta):
    return (datetime.now() + timedelta(**delta)).isoformat()


def test_upcoming_interviews_across_applications_soonest_first(
    client, make_application, make_interview
):
    acme = make_application(company="Acme", position="Backend Engineer")
    globex = make_application(company="Globex", position="Data Engineer")
    last = make_interview(acme, scheduled_at=from_now(days=9))
    middle = make_interview(globex, scheduled_at=from_now(days=5))
    first = make_interview(acme, scheduled_at=from_now(hours=1))

    response = client.get("/interviews/upcoming")

    assert response.status_code == 200
    acme_info = {"company": "Acme", "position": "Backend Engineer"}
    globex_info = {"company": "Globex", "position": "Data Engineer"}
    assert response.json() == [
        {**first, **acme_info},
        {**middle, **globex_info},
        {**last, **acme_info},
    ]


def test_upcoming_interviews_excludes_past_ones(client, make_application, make_interview):
    application = make_application()
    make_interview(application, scheduled_at=from_now(minutes=-5))
    upcoming = make_interview(application, scheduled_at=from_now(minutes=5))

    assert [i["id"] for i in client.get("/interviews/upcoming").json()] == [upcoming["id"]]


def test_upcoming_interviews_is_empty_without_interviews(client, make_application):
    make_application()
    response = client.get("/interviews/upcoming")

    assert response.status_code == 200
    assert response.json() == []
# &end[UpcomingInterviews]


# &begin[UpdateInterview]
def test_update_interview_changes_only_sent_fields(client, make_application, make_interview):
    application = make_application()
    interview = make_interview(application, interviewer="Sam Doe")
    changes = {"scheduled_at": "2027-01-20T11:00:00", "type": "onsite", "location": "Main St 1"}

    response = client.patch(f"{interviews_url(application)}/{interview['id']}", json=changes)

    assert response.status_code == 200
    assert response.json() == {**interview, **changes}
    assert client.get(interviews_url(application)).json() == [response.json()]


def test_update_interview_null_clears_optional_field(client, make_application, make_interview):
    application = make_application()
    interview = make_interview(application, notes="Bring laptop")

    response = client.patch(
        f"{interviews_url(application)}/{interview['id']}", json={"notes": None}
    )

    assert response.status_code == 200
    assert response.json()["notes"] is None


@pytest.mark.parametrize(
    "changes",
    [{"scheduled_at": None}, {"type": None}, {"type": "lunch"}, {"scheduled_at": "2027-01-15"}],
)
def test_update_interview_rejects_invalid_input(
    client, make_application, make_interview, changes
):
    application = make_application()
    interview = make_interview(application)

    response = client.patch(f"{interviews_url(application)}/{interview['id']}", json=changes)

    assert response.status_code == 422
    assert client.get(interviews_url(application)).json() == [interview]


def test_update_interview_not_found(client, make_application, make_interview):
    first, second = make_application(), make_application()
    interview = make_interview(first)

    assert client.patch(f"{interviews_url(first)}/999", json={}).status_code == 404
    # An interview can only be reached through its own application.
    url = f"{interviews_url(second)}/{interview['id']}"
    assert client.patch(url, json={"notes": "x"}).status_code == 404
# &end[UpdateInterview]


# &begin[DeleteInterview]
def test_delete_interview(client, make_application, make_interview):
    application = make_application()
    interview, other = make_interview(application), make_interview(application)
    url = f"{interviews_url(application)}/{interview['id']}"

    assert client.delete(url).status_code == 204
    assert client.get(interviews_url(application)).json() == [other]
    assert client.delete(url).status_code == 404


def test_delete_interview_of_other_application_returns_404(
    client, make_application, make_interview
):
    first, second = make_application(), make_application()
    interview = make_interview(first)

    assert client.delete(f"{interviews_url(second)}/{interview['id']}").status_code == 404
    assert client.get(interviews_url(first)).json() == [interview]
# &end[DeleteInterview]


# &begin[DeleteApplication]
def test_deleting_application_deletes_its_interviews(client, make_application, make_interview):
    application = make_application()
    make_interview(application)
    client.delete(f"/applications/{application['id']}")

    # SQLite reuses the deleted row's id, so an orphaned interview would show up here.
    reused = make_application()
    assert reused["id"] == application["id"]
    assert client.get(interviews_url(reused)).json() == []
# &end[DeleteApplication]
