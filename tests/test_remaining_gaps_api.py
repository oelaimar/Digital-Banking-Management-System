PASSWORD = "Password123!"


def _headers(client, email):
    response = client.post("/auth/login", json={"email": email, "password": PASSWORD})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_blocked_manager_cannot_receive_a_client(client, seeded):
    admin = _headers(client, "admin@email.com")
    nadia_id, omar_id = 2, 5
    assert client.patch(f"/users/{nadia_id}/block", headers=admin).status_code == 200

    response = client.put(
        f"/assignments/clients/{omar_id}", json={"manager_id": nadia_id}, headers=admin
    )

    assert response.status_code >= 400
    assert "blocked manager" in response.text.lower()


def test_blocking_an_already_blocked_user_is_refused(client, seeded):
    admin = _headers(client, "admin@email.com")
    omar_id = 5
    assert client.patch(f"/users/{omar_id}/block", headers=admin).status_code == 200

    response = client.patch(f"/users/{omar_id}/block", headers=admin)

    assert response.status_code >= 400
    assert "already blocked" in response.text.lower()


def test_blocking_or_unblocking_an_unknown_account_returns_404(client, seeded):
    manager = _headers(client, "karim@email.com")

    assert client.patch("/accounts/99999/block", headers=manager).status_code == 404
    assert client.patch("/accounts/99999/unblock", headers=manager).status_code == 404
