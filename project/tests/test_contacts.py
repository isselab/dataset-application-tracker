import pytest


@pytest.fixture
def make_contact(client):
    """Add a contact through the API and return its JSON body."""

    def _make(**overrides):
        response = client.post("/contacts", json={"name": "Sam Doe", **overrides})
        assert response.status_code == 201, response.text
        return response.json()

    return _make


# &begin[AddContact]
def test_add_contact_with_all_fields(client):
    payload = {
        "name": "Sam Doe",
        "company": "Acme",
        "email": "sam@acme.example",
        "phone": "+49 30 1234567",
        "role": "Recruiter",
        "notes": "Met at a job fair",
    }
    response = client.post("/contacts", json=payload)

    assert response.status_code == 201
    body = response.json()
    assert {key: body[key] for key in payload} == payload


def test_add_contact_needs_only_a_name(make_contact):
    body = make_contact(name="  Sam Doe ")

    assert body["name"] == "Sam Doe"
    for field in ("company", "email", "phone", "role", "notes"):
        assert body[field] is None


@pytest.mark.parametrize(
    "payload",
    [
        {"company": "Acme"},
        {"name": None},
        {"name": ""},
        {"name": "   "},
        {"name": "Sam", "email": "sam"},
        {"name": "Sam", "email": "sam@acme"},
        {"name": "Sam", "email": "sam doe@acme.example"},
    ],
)
def test_add_contact_rejects_invalid_input(client, payload):
    assert client.post("/contacts", json=payload).status_code == 422
    assert client.get("/contacts").json() == []
# &end[AddContact]


# &begin[ListContacts]
def test_list_contacts_is_empty_initially(client):
    response = client.get("/contacts")

    assert response.status_code == 200
    assert response.json() == []


def test_list_contacts_sorted_by_name_ignoring_case_and_accents(client, make_contact):
    for name in ("Zoe", "adam", "Özlem", "Peter", "Bea"):
        make_contact(name=name)

    names = [c["name"] for c in client.get("/contacts").json()]
    assert names == ["adam", "Bea", "Özlem", "Peter", "Zoe"]


def test_list_contacts_keeps_people_with_the_same_name(client, make_contact):
    first, second = make_contact(company="Acme"), make_contact(company="Globex")

    assert client.get("/contacts").json() == [first, second]
# &end[ListContacts]


# &begin[GetContact]
def test_get_contact(client, make_contact):
    make_contact(name="Someone Else")
    contact = make_contact()

    response = client.get(f"/contacts/{contact['id']}")

    assert response.status_code == 200
    assert response.json() == {**contact, "applications": []}


def test_get_missing_contact_returns_404(client):
    assert client.get("/contacts/999").status_code == 404
# &end[GetContact]


# &begin[UpdateContact]
def test_update_contact_changes_only_sent_fields(client, make_contact):
    contact = make_contact(company="Acme", notes="Friendly")
    url = f"/contacts/{contact['id']}"
    changes = {"name": "Sam Smith", "email": "sam@acme.example", "notes": None}

    response = client.patch(url, json=changes)

    assert response.status_code == 200
    assert response.json() == {**contact, **changes}
    assert client.get("/contacts").json() == [response.json()]


@pytest.mark.parametrize("changes", [{"name": None}, {"name": " "}, {"email": "sam"}])
def test_update_contact_rejects_invalid_input(client, make_contact, changes):
    contact = make_contact()
    url = f"/contacts/{contact['id']}"

    assert client.patch(url, json=changes).status_code == 422
    assert client.get("/contacts").json() == [contact]


def test_update_missing_contact_returns_404(client):
    assert client.patch("/contacts/999", json={"name": "Sam"}).status_code == 404
# &end[UpdateContact]


# &begin[DeleteContact]
def test_delete_contact(client, make_contact):
    contact, other = make_contact(), make_contact()
    url = f"/contacts/{contact['id']}"

    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404
    assert client.get("/contacts").json() == [other]
    assert client.delete(url).status_code == 404
# &end[DeleteContact]


# &begin[ContactLinks]
def links_url(application):
    return f"/applications/{application['id']}/contacts"


def link(client, application, contact):
    response = client.put(f"{links_url(application)}/{contact['id']}")
    assert response.status_code == 204, response.text


# &begin[ListApplicationContacts]
def test_application_lists_its_own_contacts_sorted_by_name(client, make_application, make_contact):
    first, second = make_application(), make_application()
    zoe, adam, bea = (make_contact(name=name) for name in ("Zoe", "adam", "Bea"))
    for contact in (zoe, adam):
        link(client, first, contact)
    for contact in (zoe, bea):
        link(client, second, contact)

    assert client.get(links_url(first)).json() == [adam, zoe]
    assert client.get(links_url(second)).json() == [bea, zoe]


def test_application_without_contacts_has_empty_list(client, make_application, make_contact):
    make_contact()
    response = client.get(links_url(make_application()))

    assert response.status_code == 200
    assert response.json() == []


def test_list_contacts_of_missing_application_returns_404(client):
    assert client.get("/applications/999/contacts").status_code == 404
# &end[ListApplicationContacts]


# &begin[LinkContact]
def test_linking_twice_keeps_one_link(client, make_application, make_contact):
    application, contact = make_application(), make_contact()
    link(client, application, contact)
    link(client, application, contact)

    assert client.get(links_url(application)).json() == [contact]


def test_link_missing_application_or_contact_returns_404(client, make_application, make_contact):
    application, contact = make_application(), make_contact()

    assert client.put(f"{links_url(application)}/999").status_code == 404
    assert client.put(f"/applications/999/contacts/{contact['id']}").status_code == 404
# &end[LinkContact]


# &begin[UnlinkContact]
def test_unlink_removes_only_that_link(client, make_application, make_contact):
    first, second, contact = make_application(), make_application(), make_contact()
    link(client, first, contact)
    link(client, second, contact)
    url = f"{links_url(first)}/{contact['id']}"

    assert client.delete(url).status_code == 204
    assert client.get(links_url(first)).json() == []
    assert client.get(links_url(second)).json() == [contact]
    assert client.get("/contacts").json() == [contact]
    # The link is gone now, so removing it again fails.
    assert client.delete(url).status_code == 404
# &end[UnlinkContact]


# &begin[ListContactApplications]
def test_opened_contact_shows_its_applications_newest_first(
    client, make_application, make_contact
):
    contact, other = make_contact(), make_contact()
    old = make_application(company="Acme", position="Dev", applied_date="2026-11-01")
    new = make_application(company="Globex", position="Data Engineer", applied_date="2026-12-01")
    unrelated = make_application(company="Initech")
    for application in (old, new):
        link(client, application, contact)
    link(client, unrelated, other)
    client.put(f"/applications/{old['id']}/state", json={"state": "screening"})

    assert client.get(f"/contacts/{contact['id']}").json()["applications"] == [
        {"id": new["id"], "company": "Globex", "position": "Data Engineer", "state": "applied"},
        {"id": old["id"], "company": "Acme", "position": "Dev", "state": "screening"},
    ]


def test_unlinked_application_disappears_from_contact(client, make_application, make_contact):
    application, contact = make_application(), make_contact()
    link(client, application, contact)
    client.delete(f"{links_url(application)}/{contact['id']}")

    assert client.get(f"/contacts/{contact['id']}").json()["applications"] == []
# &end[ListContactApplications]


# SQLite reuses a deleted row's id, so a leftover link would show up on the new row.
# &begin[DeleteApplication]
def test_deleting_application_keeps_contact_and_removes_link(
    client, make_application, make_contact
):
    application, contact = make_application(), make_contact()
    link(client, application, contact)

    assert client.delete(f"/applications/{application['id']}").status_code == 204

    opened = client.get(f"/contacts/{contact['id']}").json()
    assert opened == {**contact, "applications": []}
    reused = make_application()
    assert reused["id"] == application["id"]
    assert client.get(links_url(reused)).json() == []
# &end[DeleteApplication]


# &begin[DeleteContact]
def test_deleting_contact_keeps_application_and_removes_link(
    client, make_application, make_contact
):
    application, contact = make_application(), make_contact()
    link(client, application, contact)

    assert client.delete(f"/contacts/{contact['id']}").status_code == 204

    assert client.get(f"/applications/{application['id']}").json() == application
    reused = make_contact()
    assert reused["id"] == contact["id"]
    assert client.get(links_url(application)).json() == []
# &end[DeleteContact]
# &end[ContactLinks]
