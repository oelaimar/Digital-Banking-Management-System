PASSWORD = "Password123!"


def _headers(client, email):
    response = client.post("/auth/login", json={"email": email, "password": PASSWORD})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_manager_lists_own_clients(client, seeded):
    response = client.get("/managers/me/clients", headers=_headers(client, "karim@email.com"))

    assert response.status_code == 200
    assert "sara@email.com" in response.text


def test_manager_without_clients_gets_empty_page(client, seeded):
    response = client.get("/managers/me/clients", headers=_headers(client, "nadia@email.com"))

    assert response.status_code == 200
    assert "sara@email.com" not in response.text


def test_manager_reads_own_client(client, seeded):
    sara_id = 3
    response = client.get(
        f"/managers/me/clients/{sara_id}", headers=_headers(client, "karim@email.com")
    )

    assert response.status_code == 200
    assert response.json()["email"] == "sara@email.com"


def test_manager_cannot_read_a_client_of_another_manager(client, seeded):
    sara_id = 3
    response = client.get(
        f"/managers/me/clients/{sara_id}", headers=_headers(client, "nadia@email.com")
    )

    assert response.status_code in (403, 404)
    assert "sara@email.com" not in response.text


def test_client_cannot_use_manager_routes(client, seeded):
    headers = _headers(client, "sara@email.com")

    assert client.get("/managers/me/clients", headers=headers).status_code == 403
    assert client.get("/managers/me/clients/3", headers=headers).status_code == 403
