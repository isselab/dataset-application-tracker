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
