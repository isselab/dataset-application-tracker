from datetime import date, timedelta # &line[DueReminders]

import pytest


def reminders_url(application):
    return f"/applications/{application['id']}/reminders"


def reminder_url(reminder):
    return f"/applications/{reminder['application_id']}/reminders/{reminder['id']}"


@pytest.fixture
def make_reminder(client):
    """Add a reminder to an application through the API and return its JSON body."""

    def _make(application, **overrides):
        payload = {"text": "Follow up", "due_date": "2027-01-15", **overrides}
        response = client.post(reminders_url(application), json=payload)
        assert response.status_code == 201, response.text
        return response.json()

    return _make


# &begin[AddReminder]
def test_add_reminder(make_application, make_reminder):
    application = make_application()
    body = make_reminder(application, text="  Send thank-you note ", due_date="2027-02-01")

    assert body["application_id"] == application["id"]
    assert body["text"] == "Send thank-you note"
    assert body["due_date"] == "2027-02-01"
    assert body["done"] is False # &line[MarkReminderDone]


@pytest.mark.parametrize(
    "payload",
    [
        {"due_date": "2027-01-15"},
        {"text": "Follow up"},
        {"text": "   ", "due_date": "2027-01-15"},
        {"text": "Follow up", "due_date": "soon"},
    ],
    ids=["no-text", "no-due-date", "blank-text", "not-a-date"],
)
def test_add_reminder_rejects_invalid_input(client, make_application, payload):
    application = make_application()
    assert client.post(reminders_url(application), json=payload).status_code == 422
    assert client.get(reminders_url(application)).json() == []


def test_add_reminder_missing_application_returns_404(client):
    payload = {"text": "Follow up", "due_date": "2027-01-15"}
    assert client.post("/applications/999/reminders", json=payload).status_code == 404
# &end[AddReminder]


# &begin[ListReminders]
def test_list_reminders_earliest_due_date_first(client, make_application, make_reminder):
    application = make_application()
    late = make_reminder(application, due_date="2027-03-01")
    early = make_reminder(application, due_date="2027-01-01")
    middle = make_reminder(application, due_date="2027-02-01")
    same_day = make_reminder(application, due_date="2027-02-01")

    response = client.get(reminders_url(application))

    assert response.status_code == 200
    assert response.json() == [early, middle, same_day, late]


def test_list_reminders_is_per_application(client, make_application, make_reminder):
    first, second = make_application(), make_application()
    reminder = make_reminder(first)

    assert client.get(reminders_url(first)).json() == [reminder]
    assert client.get(reminders_url(second)).json() == []


def test_list_reminders_missing_application_returns_404(client):
    assert client.get("/applications/999/reminders").status_code == 404
# &end[ListReminders]


# &begin[DueReminders]
def days_from_today(days):
    return (date.today() + timedelta(days=days)).isoformat()


def test_due_reminders_across_applications_oldest_first(client, make_application, make_reminder):
    acme = make_application(company="Acme", position="Backend Engineer")
    globex = make_application(company="Globex", position="Data Engineer")
    today = make_reminder(acme, due_date=days_from_today(0))
    yesterday = make_reminder(globex, due_date=days_from_today(-1))
    oldest = make_reminder(acme, due_date=days_from_today(-30))

    response = client.get("/reminders/due")

    assert response.status_code == 200
    acme_info = {"company": "Acme", "position": "Backend Engineer"}
    globex_info = {"company": "Globex", "position": "Data Engineer"}
    assert response.json() == [
        {**oldest, **acme_info},
        {**yesterday, **globex_info},
        {**today, **acme_info},
    ]


def test_due_reminders_excludes_future_ones(client, make_application, make_reminder):
    make_reminder(make_application(), due_date=days_from_today(1))

    assert client.get("/reminders/due").json() == []


# &begin[MarkReminderDone]
def test_due_reminders_excludes_done_ones(client, make_application, make_reminder):
    application = make_application()
    done = make_reminder(application, due_date=days_from_today(-1))
    still_open = make_reminder(application, due_date=days_from_today(-1))
    client.patch(reminder_url(done), json={"done": True})

    assert [r["id"] for r in client.get("/reminders/due").json()] == [still_open["id"]]
# &end[MarkReminderDone]


# &begin[HideClosedApplications]
def move(client, application, *states):
    for state in states:
        response = client.put(f"/applications/{application['id']}/state", json={"state": state})
        assert response.status_code == 200, response.text


def due_ids(client):
    return [r["id"] for r in client.get("/reminders/due").json()]


@pytest.mark.parametrize(
    "states", [["offer", "accepted"], ["rejected"], ["withdrawn"]], ids=lambda s: s[-1]
)
def test_due_reminders_hides_closed_applications_until_undone(
    client, make_application, make_reminder, states
):
    closed, other = make_application(), make_application()
    reminder = make_reminder(closed, due_date=days_from_today(-1))
    other_reminder = make_reminder(other, due_date=days_from_today(0))

    move(client, closed, *states)
    assert due_ids(client) == [other_reminder["id"]]
    # The application's own list still shows it.
    assert client.get(reminders_url(closed)).json() == [reminder]

    assert client.post(f"/applications/{closed['id']}/state/undo").status_code == 200
    assert due_ids(client) == [reminder["id"], other_reminder["id"]]


@pytest.mark.parametrize("state", ["screening", "interview", "offer"])
def test_due_reminders_keeps_open_applications(client, make_application, make_reminder, state):
    application = make_application()
    reminder = make_reminder(application, due_date=days_from_today(0))
    move(client, application, state)

    assert due_ids(client) == [reminder["id"]]
# &end[HideClosedApplications]
# &end[DueReminders]


# &begin[UpdateReminder]
@pytest.mark.parametrize("changes", [{"text": "Call"}, {"due_date": "2027-05-01"}])
def test_update_reminder_changes_only_sent_fields(
    client, make_application, make_reminder, changes
):
    reminder = make_reminder(make_application())

    response = client.patch(reminder_url(reminder), json=changes)

    assert response.status_code == 200
    assert response.json() == {**reminder, **changes}


@pytest.mark.parametrize(
    "changes",
    [
        {"text": None},
        {"text": " "},
        {"due_date": None},
        {"due_date": "soon"},
        {"done": None}, # &line[MarkReminderDone]
    ],
)
def test_update_reminder_rejects_invalid_input(client, make_application, make_reminder, changes):
    application = make_application()
    reminder = make_reminder(application)

    assert client.patch(reminder_url(reminder), json=changes).status_code == 422
    assert client.get(reminders_url(application)).json() == [reminder]


def test_update_reminder_not_found(client, make_application, make_reminder):
    reminder = make_reminder(make_application())
    other = make_application()

    for url in (f"{reminders_url(other)}/{reminder['id']}", f"{reminders_url(other)}/999"):
        assert client.patch(url, json={"text": "Call"}).status_code == 404


# &begin[MarkReminderDone]
def test_mark_reminder_done_and_reopen(client, make_application, make_reminder):
    application = make_application()
    reminder = make_reminder(application)

    response = client.patch(reminder_url(reminder), json={"done": True})
    assert response.status_code == 200
    assert response.json() == {**reminder, "done": True}
    # Done reminders stay in the list.
    assert client.get(reminders_url(application)).json() == [{**reminder, "done": True}]

    assert client.patch(reminder_url(reminder), json={"done": False}).json() == reminder
# &end[MarkReminderDone]
# &end[UpdateReminder]


# &begin[DeleteReminder]
def test_delete_reminder(client, make_application, make_reminder):
    application = make_application()
    reminder, kept = make_reminder(application), make_reminder(application)

    assert client.delete(reminder_url(reminder)).status_code == 204
    assert client.get(reminders_url(application)).json() == [kept]
    assert client.delete(reminder_url(reminder)).status_code == 404


def test_delete_reminder_of_other_application_returns_404(client, make_application, make_reminder):
    first, second = make_application(), make_application()
    reminder = make_reminder(first)

    assert client.delete(f"{reminders_url(second)}/{reminder['id']}").status_code == 404
    assert client.get(reminders_url(first)).json() == [reminder]
# &end[DeleteReminder]


# &begin[DeleteApplication]
def test_deleting_application_deletes_its_reminders(client, make_application, make_reminder):
    application = make_application()
    make_reminder(application)
    assert client.delete(f"/applications/{application['id']}").status_code == 204

    # SQLite reuses the id, so an orphaned reminder would show up here.
    new_application = make_application()
    assert new_application["id"] == application["id"]
    assert client.get(reminders_url(new_application)).json() == []
# &end[DeleteApplication]
