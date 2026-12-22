from datetime import date, timedelta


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
