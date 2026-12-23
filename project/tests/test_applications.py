from datetime import date, timedelta
import pytest # &line[ChangeState]


# &begin[CreateApplication]
def test_create_application_with_all_fields(client):
    payload = {
        "company": "Acme",
        "position": "Backend Engineer",
        "location": "Berlin",
        "work_mode": "hybrid",
        "job_url": "https://acme.example/jobs/42",
        "source": "LinkedIn",
        "salary_min": 60000,
        "salary_max": 75000,
        "salary_currency": "eur",
        "applied_date": "2026-12-01",
        "notes": "Referred by a friend",
    }
    response = client.post("/applications", json=payload)

    assert response.status_code == 201
    body = response.json()
    assert body["id"] > 0
    assert body["salary_currency"] == "EUR"
    assert body["work_mode"] == "hybrid"
    assert body["job_url"] == "https://acme.example/jobs/42"
    assert body["applied_date"] == "2026-12-01"
    assert "created_at" in body


def test_create_application_minimal_defaults_applied_date_to_today(client):
    response = client.post("/applications", json={"company": "Acme", "position": "Dev"})

    assert response.status_code == 201
    body = response.json()
    assert body["applied_date"] == date.today().isoformat()
    assert body["work_mode"] is None
    assert body["salary_min"] is None


def test_rejects_unknown_work_mode(client):
    response = client.post(
        "/applications", json={"company": "Acme", "position": "Dev", "work_mode": "office"}
    )
    assert response.status_code == 422


def test_rejects_inverted_salary_range(client):
    response = client.post(
        "/applications",
        json={
            "company": "Acme",
            "position": "Dev",
            "salary_min": 90000,
            "salary_max": 50000,
            "salary_currency": "USD",
        },
    )
    assert response.status_code == 422


def test_requires_currency_when_salary_given(client):
    response = client.post(
        "/applications", json={"company": "Acme", "position": "Dev", "salary_min": 50000}
    )
    assert response.status_code == 422


def test_rejects_invalid_url_and_missing_company(client):
    assert client.post(
        "/applications", json={"company": "Acme", "position": "Dev", "job_url": "not a url"}
    ).status_code == 422
    assert client.post("/applications", json={"position": "Dev"}).status_code == 422


# &begin[Validation]
def test_rejects_future_applied_date(client):
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    response = client.post(
        "/applications", json={"company": "Acme", "position": "Dev", "applied_date": tomorrow}
    )
    assert response.status_code == 422


def test_accepts_applied_date_of_today(client):
    today = date.today().isoformat()
    response = client.post(
        "/applications", json={"company": "Acme", "position": "Dev", "applied_date": today}
    )
    assert response.status_code == 201
# &end[Validation]
# &end[CreateApplication]


# &begin[ListApplications]
def test_list_is_empty_initially(client):
    response = client.get("/applications")
    assert response.status_code == 200
    assert response.json() == []


def test_list_returns_all_newest_applied_first(client, make_application):
    older = make_application(company="Old Co", applied_date="2026-11-01")
    newer = make_application(company="New Co", applied_date="2026-12-10")

    response = client.get("/applications")

    assert response.status_code == 200
    assert [a["id"] for a in response.json()] == [newer["id"], older["id"]]
# &end[ListApplications]


# &begin[GetApplication]
def test_get_application(client, make_application):
    created = make_application(location="Berlin", work_mode="remote")

    response = client.get(f"/applications/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created


def test_get_missing_application_returns_404(client):
    response = client.get("/applications/999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Application not found"
# &end[GetApplication]


# &begin[UpdateApplication]
def test_update_changes_only_sent_fields(client, make_application):
    created = make_application(location="Berlin", notes="first call", source="LinkedIn")

    response = client.patch(f"/applications/{created['id']}", json={"notes": "second call"})

    assert response.status_code == 200
    body = response.json()
    assert body["notes"] == "second call"
    assert body["location"] == "Berlin"
    assert body["source"] == "LinkedIn"
    assert body["company"] == created["company"]


def test_update_persists(client, make_application):
    created = make_application()
    client.patch(f"/applications/{created['id']}", json={"work_mode": "onsite"})

    assert client.get(f"/applications/{created['id']}").json()["work_mode"] == "onsite"


def test_update_null_clears_optional_field(client, make_application):
    created = make_application(location="Berlin")

    response = client.patch(f"/applications/{created['id']}", json={"location": None})

    assert response.status_code == 200
    assert response.json()["location"] is None


def test_update_cannot_clear_required_field(client, make_application):
    created = make_application()

    response = client.patch(f"/applications/{created['id']}", json={"company": None})

    assert response.status_code == 422


def test_update_validates_salary_against_stored_values(client, make_application):
    created = make_application(salary_min=50000, salary_max=60000, salary_currency="EUR")
    url = f"/applications/{created['id']}"

    assert client.patch(url, json={"salary_min": 70000}).status_code == 422
    assert client.patch(url, json={"salary_currency": None}).status_code == 422

    response = client.patch(url, json={"salary_max": 80000, "salary_currency": "usd"})
    assert response.status_code == 200
    assert response.json()["salary_max"] == 80000
    assert response.json()["salary_currency"] == "USD"


def test_update_rejects_invalid_values(client, make_application):
    created = make_application()
    url = f"/applications/{created['id']}"

    assert client.patch(url, json={"work_mode": "office"}).status_code == 422
    assert client.patch(url, json={"job_url": "not a url"}).status_code == 422


def test_update_missing_application_returns_404(client):
    assert client.patch("/applications/999", json={"notes": "x"}).status_code == 404


# &begin[Validation]
def test_update_rejects_future_applied_date(client, make_application):
    created = make_application()
    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    response = client.patch(f"/applications/{created['id']}", json={"applied_date": tomorrow})

    assert response.status_code == 422
    assert client.get(f"/applications/{created['id']}").json()["applied_date"] == created["applied_date"]
# &end[Validation]
# &end[UpdateApplication]


# &begin[DeleteApplication]
def test_delete_application(client, make_application):
    created = make_application()

    response = client.delete(f"/applications/{created['id']}")

    assert response.status_code == 204
    assert response.content == b""
    assert client.get(f"/applications/{created['id']}").status_code == 404


def test_delete_missing_application_returns_404(client):
    assert client.delete("/applications/999").status_code == 404
# &end[DeleteApplication]


# &begin[ApplicationState]
def test_new_application_starts_as_applied(client, make_application):
    created = make_application()

    assert created["state"] == "applied"
    assert client.get(f"/applications/{created['id']}").json()["state"] == "applied"


def test_create_ignores_requested_state(client):
    response = client.post(
        "/applications", json={"company": "Acme", "position": "Dev", "state": "offer"}
    )

    assert response.status_code == 201
    assert response.json()["state"] == "applied"


def test_patch_cannot_change_state(client, make_application):
    created = make_application()

    client.patch(f"/applications/{created['id']}", json={"state": "accepted"})

    assert client.get(f"/applications/{created['id']}").json()["state"] == "applied"
# &end[ApplicationState]


# &begin[ChangeState]
def move(client, application_id, *states):
    """Walk an application through `states`, asserting each move succeeds."""
    for state in states:
        response = client.put(f"/applications/{application_id}/state", json={"state": state})
        assert response.status_code == 200, response.text
    return response


def test_change_state_through_full_process(client, make_application):
    created = make_application()

    response = move(client, created["id"], "screening", "interview", "offer", "accepted")

    assert response.json()["state"] == "accepted"
    assert client.get(f"/applications/{created['id']}").json()["state"] == "accepted"


def test_change_state_can_skip_steps(client, make_application):
    created = make_application()

    assert move(client, created["id"], "offer").json()["state"] == "offer"


def test_rejected_cannot_go_to_offer(client, make_application):
    created = make_application()
    move(client, created["id"], "rejected")

    response = client.put(f"/applications/{created['id']}/state", json={"state": "offer"})

    assert response.status_code == 409
    detail = response.json()["detail"]
    assert detail["current_state"] == "rejected"
    assert detail["allowed_states"] == []
    assert "final" in detail["message"]


@pytest.mark.parametrize("final_state", ["accepted", "rejected", "withdrawn"])
@pytest.mark.parametrize("target", ["applied", "screening", "interview", "offer", "accepted", "rejected", "withdrawn"])
def test_final_states_cannot_change(client, make_application, final_state, target):
    created = make_application()
    path = ["offer", "accepted"] if final_state == "accepted" else [final_state]
    move(client, created["id"], *path)

    response = client.put(f"/applications/{created['id']}/state", json={"state": target})

    assert response.status_code == 409
    assert response.json()["detail"]["allowed_states"] == []
    assert client.get(f"/applications/{created['id']}").json()["state"] == final_state


def test_disallowed_move_lists_possible_states(client, make_application):
    created = make_application()

    response = client.put(f"/applications/{created['id']}/state", json={"state": "accepted"})

    assert response.status_code == 409
    detail = response.json()["detail"]
    assert detail["current_state"] == "applied"
    assert detail["allowed_states"] == ["screening", "interview", "offer", "rejected", "withdrawn"]
    assert "screening, interview, offer, rejected, withdrawn" in detail["message"]


def test_cannot_move_backwards(client, make_application):
    created = make_application()
    move(client, created["id"], "interview")

    response = client.put(f"/applications/{created['id']}/state", json={"state": "screening"})

    assert response.status_code == 409
    assert response.json()["detail"]["allowed_states"] == ["offer", "rejected", "withdrawn"]
    assert client.get(f"/applications/{created['id']}").json()["state"] == "interview"


def test_cannot_move_to_same_state(client, make_application):
    created = make_application()

    response = client.put(f"/applications/{created['id']}/state", json={"state": "applied"})

    assert response.status_code == 409


def test_change_state_rejects_unknown_state(client, make_application):
    created = make_application()

    response = client.put(f"/applications/{created['id']}/state", json={"state": "ghosted"})

    assert response.status_code == 422


def test_change_state_missing_application_returns_404(client):
    response = client.put("/applications/999/state", json={"state": "screening"})
    assert response.status_code == 404
# &end[ChangeState]


# &begin[StateHistory]
def history(client, application_id):
    response = client.get(f"/applications/{application_id}/history")
    assert response.status_code == 200, response.text
    return response.json()


def test_creating_application_is_first_history_entry(client, make_application):
    created = make_application()

    entries = history(client, created["id"])

    assert len(entries) == 1
    assert entries[0]["from_state"] is None
    assert entries[0]["to_state"] == "applied"
    assert entries[0]["note"] is None
    assert entries[0]["changed_at"]


def test_history_records_state_changes_oldest_first(client, make_application):
    created = make_application()
    url = f"/applications/{created['id']}/state"
    client.put(url, json={"state": "screening", "note": "Recruiter called"})
    client.put(url, json={"state": "interview"})

    entries = history(client, created["id"])

    assert [(e["from_state"], e["to_state"]) for e in entries] == [
        (None, "applied"),
        ("applied", "screening"),
        ("screening", "interview"),
    ]
    assert [e["note"] for e in entries] == [None, "Recruiter called", None]
    assert [e["changed_at"] for e in entries] == sorted(e["changed_at"] for e in entries)


def test_rejected_state_change_is_not_recorded(client, make_application):
    created = make_application()

    response = client.put(
        f"/applications/{created['id']}/state", json={"state": "accepted", "note": "too early"}
    )

    assert response.status_code == 409
    assert len(history(client, created["id"])) == 1


def test_history_is_per_application(client, make_application):
    first = make_application(company="First")
    second = make_application(company="Second")
    client.put(f"/applications/{first['id']}/state", json={"state": "rejected"})

    assert len(history(client, first["id"])) == 2
    assert len(history(client, second["id"])) == 1


def test_deleting_application_deletes_its_history(client, make_application):
    created = make_application()
    client.put(f"/applications/{created['id']}/state", json={"state": "withdrawn"})
    client.delete(f"/applications/{created['id']}")

    # SQLite may reuse the freed id; the new application must start with a clean history.
    replacement = make_application(company="Replacement")

    assert replacement["id"] == created["id"]
    assert [e["to_state"] for e in history(client, replacement["id"])] == ["applied"]


def test_history_missing_application_returns_404(client):
    assert client.get("/applications/999/history").status_code == 404
# &end[StateHistory]


# &begin[UndoStateChange]
def undo(client, application_id, **body):
    return client.post(f"/applications/{application_id}/state/undo", json=body or None)


def test_undo_reverts_last_state_change(client, make_application):
    created = make_application()
    move(client, created["id"], "screening", "interview")

    response = undo(client, created["id"])

    assert response.status_code == 200
    assert response.json()["state"] == "screening"
    assert client.get(f"/applications/{created['id']}").json()["state"] == "screening"


def test_undo_leaves_final_state(client, make_application):
    created = make_application()
    move(client, created["id"], "interview", "rejected")

    response = undo(client, created["id"])

    assert response.status_code == 200
    assert response.json()["state"] == "interview"
    # Normal transition rules apply again after the undo.
    assert move(client, created["id"], "offer").json()["state"] == "offer"


def test_undo_is_recorded_in_history(client, make_application):
    created = make_application()
    move(client, created["id"], "screening", "offer")
    offer_entry = history(client, created["id"])[-1]

    undo(client, created["id"], note="Clicked the wrong state")

    entries = history(client, created["id"])
    assert len(entries) == 4
    last = entries[-1]
    assert (last["from_state"], last["to_state"]) == ("offer", "screening")
    assert last["undoes_id"] == offer_entry["id"]
    assert last["note"] == "Clicked the wrong state"
    assert all(e["undoes_id"] is None for e in entries[:-1])


def test_repeated_undo_steps_back_one_change_at_a_time(client, make_application):
    created = make_application()
    move(client, created["id"], "screening", "interview")

    assert undo(client, created["id"]).json()["state"] == "screening"
    assert undo(client, created["id"]).json()["state"] == "applied"

    entries = history(client, created["id"])
    assert [(e["from_state"], e["to_state"]) for e in entries] == [
        (None, "applied"),
        ("applied", "screening"),
        ("screening", "interview"),
        ("interview", "screening"),
        ("screening", "applied"),
    ]
    assert [e["undoes_id"] for e in entries[3:]] == [entries[2]["id"], entries[1]["id"]]


def test_undo_after_new_change_undoes_the_new_change(client, make_application):
    created = make_application()
    move(client, created["id"], "screening")
    undo(client, created["id"])
    move(client, created["id"], "interview")

    assert undo(client, created["id"]).json()["state"] == "applied"


def test_cannot_undo_creation(client, make_application):
    created = make_application()

    response = undo(client, created["id"])

    assert response.status_code == 409
    assert response.json()["detail"]["current_state"] == "applied"
    assert len(history(client, created["id"])) == 1


def test_cannot_undo_past_creation(client, make_application):
    created = make_application()
    move(client, created["id"], "withdrawn")
    undo(client, created["id"])

    assert undo(client, created["id"]).status_code == 409
    assert client.get(f"/applications/{created['id']}").json()["state"] == "applied"


def test_undo_missing_application_returns_404(client):
    assert client.post("/applications/999/state/undo").status_code == 404
# &end[UndoStateChange]
