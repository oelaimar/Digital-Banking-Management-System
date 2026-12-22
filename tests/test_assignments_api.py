ADMIN, KARIM, NADIA, SARA = "admin@email.com", "karim@email.com", "nadia@email.com", "sara@email.com"


def assign(client, auth, client_id, manager_id, who=ADMIN):
    return client.put(f"/assignments/clients/{client_id}", headers=auth(who),
                      json={"manager_id": manager_id})


class TestAssign:
    def test_assign_a_client_to_a_manager(self, client, auth):
        r = assign(client, auth, 5, 2)  # Omar -> Nadia
        assert r.status_code == 200 and r.json()["manager_id"] == 2

    def test_unknown_client_is_404(self, client, auth):
        assert assign(client, auth, 999, 1).status_code == 404

    def test_unknown_manager_is_404(self, client, auth):
        assert assign(client, auth, 5, 999).status_code == 404

    def test_a_client_cannot_be_used_as_manager(self, client, auth):
        r = assign(client, auth, 5, 3)  # Sara is a CLIENT
        assert 400 <= r.status_code < 500 and "code" in r.json()

    def test_a_manager_cannot_be_assigned_as_a_client(self, client, auth):
        r = assign(client, auth, 2, 1)  # Nadia is a MANAGER
        assert 400 <= r.status_code < 500 and "code" in r.json()


class TestReassignmentMovesAccess:
    def test_old_manager_loses_access_and_new_manager_gains_it(self, client, auth):
        opened = client.post("/accounts", headers=auth(KARIM), json={"user_id": 3, "type": "CURRENT"})
        url = f"/accounts/{opened.json()['id']}"
        assert client.get(url, headers=auth(KARIM)).status_code == 200
        assert client.get(url, headers=auth(NADIA)).status_code == 403

        assert assign(client, auth, 3, 2).status_code == 200  # Sara: Karim -> Nadia

        assert client.get(url, headers=auth(KARIM)).status_code == 403
        assert client.get(url, headers=auth(NADIA)).status_code == 200
        assert client.get(url, headers=auth(SARA)).status_code == 200  # the owner is unaffected
