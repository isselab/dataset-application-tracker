def test_get_application(client, make_application):
    created = make_application(location="Berlin", work_mode="remote")

    response = client.get(f"/applications/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created


def test_get_missing_application_returns_404(client):
    response = client.get("/applications/999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Application not found"
