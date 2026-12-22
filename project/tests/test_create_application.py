from datetime import date, timedelta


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
