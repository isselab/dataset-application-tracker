def test_delete_application(client, make_application):
    created = make_application()

    response = client.delete(f"/applications/{created['id']}")

    assert response.status_code == 204
    assert response.content == b""
    assert client.get(f"/applications/{created['id']}").status_code == 404


def test_delete_missing_application_returns_404(client):
    assert client.delete("/applications/999").status_code == 404
