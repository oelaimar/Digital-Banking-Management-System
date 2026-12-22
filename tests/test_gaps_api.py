import pytest

ADMIN, KARIM, NADIA, SARA = "admin@email.com", "karim@email.com", "nadia@email.com", "sara@email.com"


def open_account(client, auth, manager, user_id, kind="CURRENT"):
    return client.post("/accounts", headers=auth(manager), json={"user_id": user_id, "type": kind})


def test_health_endpoint_is_public(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json() == {"status": "ok"}


class TestMyAccounts:
    def test_client_lists_only_their_own_accounts(self, client, auth):
        open_account(client, auth, KARIM, 3, "CURRENT")
        open_account(client, auth, KARIM, 3, "SAVINGS")
        r = client.get("/accounts/me", headers=auth(SARA))
        body = r.json()
        assert r.status_code == 200 and body["total"] == 2
        assert {a["user_id"] for a in body["items"]} == {3}

    def test_a_client_without_accounts_gets_an_empty_page(self, client, auth):
        r = client.get("/accounts/me", headers=auth(SARA))
        assert r.status_code == 200 and r.json()["total"] == 0


class TestOpeningAnAccount:
    def test_only_clients_can_own_an_account(self, client, auth):
        r = open_account(client, auth, KARIM, 2)  # Nadia is a manager
        assert 400 <= r.status_code < 500 and "code" in r.json()

    def test_a_blocked_client_cannot_get_a_new_account(self, client, auth):
        client.patch("/users/3/block", headers=auth(ADMIN))
        r = open_account(client, auth, KARIM, 3)
        assert 400 <= r.status_code < 500 and "code" in r.json()

    def test_unknown_owner_is_404(self, client, auth):
        assert open_account(client, auth, KARIM, 999).status_code == 404


class TestUnknownAccounts:
    @pytest.fixture
    def account(self, client, auth):
        return open_account(client, auth, KARIM, 3).json()["id"]

    def test_deposit_on_an_unknown_account(self, client, auth, account):
        r = client.post("/transactions/deposits", headers=auth(SARA),
                        json={"account_id": 9999, "amount": "10.00"})
        assert r.status_code == 404

    def test_withdrawal_on_an_unknown_account(self, client, auth, account):
        r = client.post("/transactions/withdrawals", headers=auth(SARA),
                        json={"account_id": 9999, "amount": "10.00"})
        assert r.status_code == 404

    @pytest.mark.parametrize("source,destination", [("account", 9999), (9999, "account")])
    def test_transfer_with_an_unknown_account_on_either_side(
        self, client, auth, account, source, destination
    ):
        body = {"source_account_id": account if source == "account" else source,
                "destination_account_id": account if destination == "account" else destination,
                "amount": "10.00"}
        r = client.post("/transactions/transfers", headers=auth(SARA), json=body)
        assert r.status_code == 404


class TestUserFilters:
    def get(self, client, auth, query):
        r = client.get(f"/users?{query}", headers=auth(ADMIN))
        assert r.status_code == 200, r.text
        return r.json()

    def test_text_search(self, client, auth):
        body = self.get(client, auth, "q=sara")
        assert body["total"] == 1 and body["items"][0]["email"] == "sara@email.com"

    def test_text_search_treats_percent_literally(self, client, auth):
        assert self.get(client, auth, "q=%25")["total"] == 0  # '%' must not match everything

    @pytest.mark.parametrize("role,expected", [("CLIENT", 2), ("MANAGER", 2), ("ADMIN", 1)])
    def test_filter_by_role(self, client, auth, role, expected):
        assert self.get(client, auth, f"role={role}")["total"] == expected

    def test_filter_by_status(self, client, auth):
        client.patch("/users/3/block", headers=auth(ADMIN))
        assert self.get(client, auth, "status=BLOCKED")["total"] == 1
        assert self.get(client, auth, "status=ACTIVE")["total"] == 4

    def test_filters_combine(self, client, auth):
        assert self.get(client, auth, "role=CLIENT&q=omar")["total"] == 1

    def test_invalid_enum_value_is_422(self, client, auth):
        assert client.get("/users?role=BOSS", headers=auth(ADMIN)).status_code == 422

    @pytest.mark.parametrize("column", ["id", "first_name", "last_name", "email"])
    @pytest.mark.parametrize("order", ["asc", "desc"])
    def test_sorting(self, client, auth, column, order):
        values = [u[column] for u in self.get(client, auth, f"sort_by={column}&order={order}")["items"]]
        assert values == sorted(values, reverse=(order == "desc"))

    def test_unknown_sort_column_is_422(self, client, auth):
        assert client.get("/users?sort_by=password_hash", headers=auth(ADMIN)).status_code == 422


def test_assigning_the_current_manager_again_is_harmless(client, auth):
    r = client.put("/assignments/clients/3", headers=auth(ADMIN), json={"manager_id": 1})
    assert r.status_code in (200, 409)  # Sara already belongs to Karim
    assert client.get("/users/3", headers=auth(ADMIN)).status_code == 200


@pytest.mark.parametrize("q", ["_", "%25", "%25%25"])
def test_search_wildcards_are_matched_literally(client, auth, q):
    r = client.get(f"/users?q={q}", headers=auth(ADMIN))
    assert r.status_code == 200 and r.json()["total"] == 0
