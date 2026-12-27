from datetime import datetime, timedelta

import pytest

from app.agenda import service

NOW = datetime(2027, 1, 15, 12, 0)


@pytest.fixture(autouse=True)
def fixed_now(monkeypatch):
    """Pin the agenda's clock, so that same-day cases don't depend on when the tests run."""

    class FixedDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return NOW

    monkeypatch.setattr(service, "datetime", FixedDatetime)


def at(**delta):
    return (NOW + timedelta(**delta)).isoformat()


def day(days):
    return (NOW.date() + timedelta(days=days)).isoformat()


def agenda(client, **params):
    response = client.get("/agenda", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def agenda_ids(client, **params):
    return [(entry["kind"], entry["id"]) for entry in agenda(client, **params)]


def test_agenda_is_empty_without_entries(client, make_application):
    make_application()
    assert agenda(client) == []


def test_agenda_entries_show_kind_date_and_application(
    client, make_application, make_interview, make_reminder
):
    acme = make_application(company="Acme", position="Backend Engineer")
    globex = make_application(company="Globex", position="Data Engineer")
    interview = make_interview(acme, scheduled_at=at(days=2))
    reminder = make_reminder(globex, due_date=day(-1))

    assert agenda(client) == [
        {
            **reminder,
            "kind": "reminder",
            "date": day(-1),
            "company": "Globex",
            "position": "Data Engineer",
        },
        {
            **interview,
            "kind": "interview",
            "date": day(2),
            "company": "Acme",
            "position": "Backend Engineer",
        },
    ]


def test_agenda_sorted_by_date_with_reminders_first_on_same_day(
    client, make_application, make_interview, make_reminder
):
    first, second = make_application(), make_application()
    next_week = make_interview(first, scheduled_at=at(days=7))
    later_today = make_interview(second, scheduled_at=at(hours=5))
    soon_today = make_interview(first, scheduled_at=at(hours=1))
    due_today = make_reminder(first, due_date=day(0))
    also_due_today = make_reminder(second, due_date=day(0))
    overdue = make_reminder(second, due_date=day(-30))

    assert agenda_ids(client) == [
        ("reminder", overdue["id"]),
        ("reminder", due_today["id"]),
        ("reminder", also_due_today["id"]),
        ("interview", soon_today["id"]),
        ("interview", later_today["id"]),
        ("interview", next_week["id"]),
    ]


def test_agenda_excludes_past_interviews(client, make_application, make_interview):
    application = make_application()
    make_interview(application, scheduled_at=at(minutes=-5))
    upcoming = make_interview(application, scheduled_at=at(minutes=5))

    assert agenda_ids(client) == [("interview", upcoming["id"])]


# &begin[LookAhead]
@pytest.mark.parametrize(
    ("params", "last_day"), [({}, 7), ({"days": 0}, 0), ({"days": 1}, 1), ({"days": 30}, 30)]
)
def test_agenda_looks_ahead_through_the_whole_last_day(
    client, make_application, make_interview, make_reminder, params, last_day
):
    application = make_application()
    overdue = make_reminder(application, due_date=day(-400))
    reminder = make_reminder(application, due_date=day(last_day))
    interview = make_interview(application, scheduled_at=f"{day(last_day)}T23:59:59")
    make_reminder(application, due_date=day(last_day + 1))
    make_interview(application, scheduled_at=f"{day(last_day + 1)}T00:00:00")

    assert agenda_ids(client, **params) == [
        ("reminder", overdue["id"]),
        ("reminder", reminder["id"]),
        ("interview", interview["id"]),
    ]


def test_agenda_puts_upcoming_reminder_before_interview_of_that_day(
    client, make_application, make_interview, make_reminder
):
    application = make_application()
    day_before = make_interview(application, scheduled_at=f"{day(2)}T16:00:00")
    same_day = make_interview(application, scheduled_at=f"{day(3)}T08:00:00")
    reminder = make_reminder(application, due_date=day(3))

    assert agenda_ids(client) == [
        ("interview", day_before["id"]),
        ("reminder", reminder["id"]),
        ("interview", same_day["id"]),
    ]


@pytest.mark.parametrize("days", [-1, 3651, "soon"])
def test_agenda_rejects_invalid_days(client, days):
    assert client.get("/agenda", params={"days": days}).status_code == 422
# &end[LookAhead]


# &begin[MarkReminderDone]
def test_agenda_excludes_done_reminders(client, make_application, make_reminder):
    application = make_application()
    done = make_reminder(application, due_date=day(-1))
    still_open = make_reminder(application, due_date=day(-1))
    url = f"/applications/{application['id']}/reminders/{done['id']}"
    assert client.patch(url, json={"done": True}).status_code == 200

    assert agenda_ids(client) == [("reminder", still_open["id"])]
# &end[MarkReminderDone]


# &begin[HideClosedApplications]
def move(client, application, *states):
    for state in states:
        response = client.put(f"/applications/{application['id']}/state", json={"state": state})
        assert response.status_code == 200, response.text


@pytest.mark.parametrize(
    "states", [["offer", "accepted"], ["rejected"], ["withdrawn"]], ids=lambda s: s[-1]
)
def test_agenda_hides_closed_applications_until_undone(
    client, make_application, make_interview, make_reminder, states
):
    closed, other = make_application(), make_application()
    reminder = make_reminder(closed, due_date=day(-1))
    other_reminder = make_reminder(other, due_date=day(0))
    interview = make_interview(closed, scheduled_at=at(days=1))
    other_interview = make_interview(other, scheduled_at=at(days=2))

    move(client, closed, *states)
    assert agenda_ids(client) == [
        ("reminder", other_reminder["id"]),
        ("interview", other_interview["id"]),
    ]
    # The application's own lists still show them.
    assert client.get(f"/applications/{closed['id']}/reminders").json() == [reminder]
    assert client.get(f"/applications/{closed['id']}/interviews").json() == [interview]

    assert client.post(f"/applications/{closed['id']}/state/undo").status_code == 200
    assert agenda_ids(client) == [
        ("reminder", reminder["id"]),
        ("reminder", other_reminder["id"]),
        ("interview", interview["id"]),
        ("interview", other_interview["id"]),
    ]


@pytest.mark.parametrize("state", ["screening", "interview", "offer"])
def test_agenda_keeps_reminders_of_open_applications(
    client, make_application, make_reminder, state
):
    application = make_application()
    reminder = make_reminder(application, due_date=day(0))
    move(client, application, state)

    assert agenda_ids(client) == [("reminder", reminder["id"])]


def test_agenda_keeps_interviews_of_applications_with_an_offer(
    client, make_application, make_interview
):
    application = make_application()
    interview = make_interview(application, scheduled_at=at(days=1))
    move(client, application, "offer")

    assert agenda_ids(client) == [("interview", interview["id"])]
# &end[HideClosedApplications]


@pytest.mark.parametrize("path", ["/interviews/upcoming", "/reminders/due"])
def test_replaced_lists_are_gone(client, path):
    assert client.get(path).status_code == 404
