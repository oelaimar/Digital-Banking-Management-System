import pytest

ADMIN, SARA = "admin@email.com", "sara@email.com"


def new_user(**overrides):
    body = {"first_name": "Lina", "last_name": "Alaoui", "email": "Lina.Alaoui@Email.com",
            "password": "Password123!", "role": "CLIENT"}
    return {**body, **overrides}


class TestCreateUser:
    def test_admin_creates_a_client(self, client, auth):
        r = client.post("/users", headers=auth(ADMIN), json=new_user())
        body = r.json()
        assert r.status_code == 201
        assert body["email"] == "lina.alaoui@email.com"  # stored in lowercase
        assert "password" not in body and "password_hash" not in body

    def test_admin_creates_a_manager(self, client, auth):
        r = client.post("/users", headers=auth(ADMIN),
                        json=new_user(email="m@email.com", role="MANAGER"))
        assert r.status_code == 201

    def test_the_new_user_can_log_in_with_the_chosen_password(self, client, auth):
        client.post("/users", headers=auth(ADMIN), json=new_user())
        r = client.post("/auth/login",
                        json={"email": "LINA.ALAOUI@EMAIL.COM", "password": "Password123!"})
        assert r.status_code == 200

    def test_duplicate_email_is_refused(self, client, auth):
        client.post("/users", headers=auth(ADMIN), json=new_user())
        r = client.post("/users", headers=auth(ADMIN), json=new_user(email="LINA.ALAOUI@email.com"))
        assert r.status_code in (409, 422)

    @pytest.mark.parametrize("password", ["short", "x" * 65])
    def test_password_length_is_validated(self, client, auth, password):
        r = client.post("/users", headers=auth(ADMIN), json=new_user(password=password))
        assert r.status_code == 422

    def test_invalid_email_is_refused(self, client, auth):
        r = client.post("/users", headers=auth(ADMIN), json=new_user(email="not-an-email"))
        assert r.status_code == 422


class TestReadAndList:
    def test_get_user(self, client, auth):
        r = client.get("/users/3", headers=auth(ADMIN))
        assert r.status_code == 200 and r.json()["email"] == "sara@email.com"

    def test_unknown_user_is_404(self, client, auth):
        assert client.get("/users/999", headers=auth(ADMIN)).status_code == 404

    def test_list_is_paginated(self, client, auth):
        r = client.get("/users?size=2&page=1", headers=auth(ADMIN))
        body = r.json()
        assert r.status_code == 200
        assert body["total"] == 5 and body["pages"] == 3 and len(body["items"]) == 2

    def test_last_page_holds_the_remainder(self, client, auth):
        body = client.get("/users?size=2&page=3", headers=auth(ADMIN)).json()
        assert len(body["items"]) == 1

    def test_sorting_is_accepted(self, client, auth):
        r = client.get("/users?sort_by=email&order=desc", headers=auth(ADMIN))
        emails = [u["email"] for u in r.json()["items"]]
        assert r.status_code == 200 and emails == sorted(emails, reverse=True)


class TestBlockUser:
    def test_block_then_unblock(self, client, auth):
        blocked = client.patch("/users/3/block", headers=auth(ADMIN))
        assert blocked.status_code == 200 and blocked.json()["status"] == "BLOCKED"
        login = client.post("/auth/login", json={"email": SARA, "password": "Password123!"})
        assert login.status_code == 403

        unblocked = client.patch("/users/3/unblock", headers=auth(ADMIN))
        assert unblocked.status_code == 200 and unblocked.json()["status"] == "ACTIVE"
        login = client.post("/auth/login", json={"email": SARA, "password": "Password123!"})
        assert login.status_code == 200

    def test_an_admin_cannot_block_themselves(self, client, auth):
        r = client.patch("/users/4/block", headers=auth(ADMIN))
        assert r.status_code in (403, 409, 422)
        assert client.get("/users/4", headers=auth(ADMIN)).json()["status"] == "ACTIVE"

    def test_blocking_an_unknown_user_is_404(self, client, auth):
        assert client.patch("/users/999/block", headers=auth(ADMIN)).status_code == 404
