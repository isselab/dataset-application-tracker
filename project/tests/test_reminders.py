import pytest


def reminders_url(application):
    return f"/applications/{application['id']}/reminders"


def reminder_url(reminder):
    return f"/applications/{reminder['application_id']}/reminders/{reminder['id']}"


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
