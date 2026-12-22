from decimal import Decimal

import pytest

from app.accounts.models import AccountType
from app.assignments.models import Assignment
from app.transactions.limits import WITHDRAWAL_LIMITS

SARA, OMAR = "sara@email.com", "omar@email.com"
KARIM, NADIA, ADMIN = "karim@email.com", "nadia@email.com", "admin@email.com"
REJECTED = (409, 422)  # a business rule refused the operation
CURRENT_PER_OP, CURRENT_PER_DAY = WITHDRAWAL_LIMITS[AccountType.CURRENT]


class Api:
    """Small helper so the tests read like the scenario they describe."""

    def __init__(self, client, auth):
        self.client, self.auth = client, auth

    def open_account(self, manager, user_id, account_type):
        r = self.client.post("/accounts", headers=self.auth(manager),
                             json={"user_id": user_id, "type": account_type})
        assert r.status_code == 201, r.text
        return r.json()["id"]

    def deposit(self, who, account_id, amount):
        return self.client.post("/transactions/deposits", headers=self.auth(who),
                                json={"account_id": account_id, "amount": amount})

    def withdraw(self, who, account_id, amount):
        return self.client.post("/transactions/withdrawals", headers=self.auth(who),
                                json={"account_id": account_id, "amount": amount})

    def transfer(self, who, source, destination, amount):
        return self.client.post("/transactions/transfers", headers=self.auth(who),
                                json={"source_account_id": source,
                                      "destination_account_id": destination,
                                      "amount": amount})

    def balance(self, who, account_id):
        r = self.client.get(f"/accounts/{account_id}", headers=self.auth(who))
        assert r.status_code == 200, r.text
        return Decimal(str(r.json()["balance"]))


@pytest.fixture
def api(client, auth):
    return Api(client, auth)


@pytest.fixture
def world(api, session_factory):
    """Sara: CURRENT 10000.00 + SAVINGS 500.00 (manager Karim).
    Omar: CURRENT 0.00 (manager Nadia)."""
    with session_factory() as s:
        s.add(Assignment(client_id=5, manager_id=2))
        s.commit()
    ids = {
        "sara_current": api.open_account(KARIM, 3, "CURRENT"),
        "sara_savings": api.open_account(KARIM, 3, "SAVINGS"),
        "omar_current": api.open_account(NADIA, 5, "CURRENT"),
    }
    assert api.deposit(SARA, ids["sara_current"], "10000.00").status_code == 201
    assert api.deposit(SARA, ids["sara_savings"], "500.00").status_code == 201
    return ids


class TestAccounts:
    def test_manager_opens_an_account_for_their_client(self, client, auth, session_factory):
        # no 'world' fixture: start from a clean state
        r = client.post("/accounts", headers=auth(KARIM), json={"user_id": 3, "type": "CURRENT"})
        body = r.json()
        assert r.status_code == 201
        assert (body["user_id"], body["type"], body["status"]) == (3, "CURRENT", "ACTIVE")
        assert Decimal(str(body["balance"])) == 0

    def test_manager_cannot_open_an_account_for_someone_elses_client(self, client, auth):
        r = client.post("/accounts", headers=auth(NADIA), json={"user_id": 3, "type": "CURRENT"})
        assert r.status_code == 403

    def test_a_client_cannot_have_two_accounts_of_the_same_type(self, world, client, auth):
        r = client.post("/accounts", headers=auth(KARIM), json={"user_id": 3, "type": "CURRENT"})
        assert r.status_code in REJECTED

    def test_unknown_account_is_404(self, world, client, auth):
        assert client.get("/accounts/9999", headers=auth(SARA)).status_code == 404

    def test_blocking_stops_money_operations_and_unblocking_restores_them(
        self, world, api, client, auth
    ):
        acc = world["sara_current"]
        r = client.patch(f"/accounts/{acc}/block", headers=auth(KARIM))
        assert r.status_code == 200 and r.json()["status"] == "BLOCKED"

        assert api.deposit(SARA, acc, "10.00").status_code in REJECTED
        assert api.withdraw(SARA, acc, "10.00").status_code in REJECTED
        assert api.balance(SARA, acc) == Decimal("10000.00")

        again = client.patch(f"/accounts/{acc}/block", headers=auth(KARIM))
        assert again.status_code in REJECTED  # already blocked

        assert client.patch(f"/accounts/{acc}/unblock", headers=auth(KARIM)).status_code == 200
        assert api.deposit(SARA, acc, "10.00").status_code == 201


class TestMoney:
    def test_deposit_increases_the_balance(self, world, api):
        r = api.deposit(SARA, world["sara_current"], "100.00")
        assert r.status_code == 201
        assert Decimal(str(r.json()["balance_after"])) == Decimal("10100.00")
        assert api.balance(SARA, world["sara_current"]) == Decimal("10100.00")

    def test_withdrawal_decreases_the_balance(self, world, api):
        r = api.withdraw(SARA, world["sara_current"], "250.00")
        assert r.status_code == 201
        assert api.balance(SARA, world["sara_current"]) == Decimal("9750.00")

    def test_amount_over_the_per_operation_limit_is_refused(self, world, api):
        acc = world["sara_current"]
        r = api.withdraw(SARA, acc, str(CURRENT_PER_OP + 1))
        assert r.status_code in REJECTED
        assert api.balance(SARA, acc) == Decimal("10000.00")

    def test_savings_account_has_a_lower_limit_than_current(self, world, api):
        savings_per_op, _ = WITHDRAWAL_LIMITS[AccountType.SAVINGS]
        assert savings_per_op < CURRENT_PER_OP
        r = api.withdraw(SARA, world["sara_savings"], str(savings_per_op + 1))
        assert r.status_code in REJECTED

    def test_daily_limit_applies_across_several_withdrawals(self, world, api):
        acc = world["sara_current"]
        done = Decimal(0)
        while done + CURRENT_PER_OP <= CURRENT_PER_DAY:
            assert api.withdraw(SARA, acc, str(CURRENT_PER_OP)).status_code == 201
            done += CURRENT_PER_OP
        # one more full-size withdrawal would cross the daily limit
        assert api.withdraw(SARA, acc, str(CURRENT_PER_OP)).status_code in REJECTED
        assert api.balance(SARA, acc) == Decimal("10000.00") - done

    def test_insufficient_funds(self, world, api):
        acc = world["omar_current"]  # balance 0
        assert api.withdraw(OMAR, acc, "10.00").status_code in REJECTED
        assert api.balance(OMAR, acc) == 0

    @pytest.mark.parametrize("amount", ["0", "-5.00"])
    def test_non_positive_amounts_are_invalid(self, world, api, amount):
        assert api.deposit(SARA, world["sara_current"], amount).status_code == 422

    def test_transfer_between_own_accounts(self, world, api):
        r = api.transfer(SARA, world["sara_current"], world["sara_savings"], "100.00")
        assert r.status_code == 201
        assert api.balance(SARA, world["sara_current"]) == Decimal("9900.00")
        assert api.balance(SARA, world["sara_savings"]) == Decimal("600.00")

    def test_transfer_to_another_client_is_allowed(self, world, api):
        r = api.transfer(SARA, world["sara_current"], world["omar_current"], "50.00")
        assert r.status_code == 201
        assert api.balance(SARA, world["sara_current"]) == Decimal("9950.00")
        assert api.balance(OMAR, world["omar_current"]) == Decimal("50.00")

    def test_transfer_with_insufficient_funds_moves_nothing(self, world, api):
        r = api.transfer(SARA, world["sara_savings"], world["sara_current"], "600.00")
        assert r.status_code in REJECTED
        assert api.balance(SARA, world["sara_savings"]) == Decimal("500.00")
        assert api.balance(SARA, world["sara_current"]) == Decimal("10000.00")

    def test_transfer_to_the_same_account_is_refused(self, world, api):
        acc = world["sara_current"]
        assert api.transfer(SARA, acc, acc, "10.00").status_code in REJECTED
        assert api.balance(SARA, acc) == Decimal("10000.00")

    def test_money_is_conserved_over_a_mix_of_operations(self, world, api):
        api.transfer(SARA, world["sara_current"], world["omar_current"], "300.00")
        api.transfer(SARA, world["sara_current"], world["sara_savings"], "200.00")
        api.withdraw(SARA, world["sara_current"], "100.00")
        total = sum(api.balance(who, acc) for who, acc in (
            (SARA, world["sara_current"]), (SARA, world["sara_savings"]),
            (OMAR, world["omar_current"])))
        assert total == Decimal("10500.00") - Decimal("100.00")  # only the withdrawal left


class TestHistory:
    def test_client_sees_own_history_paginated(self, world, api, client, auth):
        api.deposit(SARA, world["sara_current"], "1.00")
        r = client.get("/transactions/me?size=2&page=1", headers=auth(SARA))
        body = r.json()
        assert r.status_code == 200
        assert set(body) == {"items", "total", "page", "size", "pages"}
        assert body["total"] >= 3 and len(body["items"]) == 2

    def test_assigned_manager_can_read_the_account_history(self, world, client, auth):
        r = client.get(f"/transactions/account/{world['sara_current']}", headers=auth(KARIM))
        assert r.status_code == 200 and r.json()["total"] >= 1


class TestIdor:
    """Omar (a client) and Nadia (a manager without Sara) must never touch Sara's accounts."""

    def test_reading_someone_elses_account_is_refused(self, world, client, auth):
        url = f"/accounts/{world['sara_current']}"
        assert client.get(url, headers=auth(OMAR)).status_code == 403
        assert client.get(url, headers=auth(NADIA)).status_code == 403

    def test_reading_someone_elses_history_is_refused(self, world, client, auth):
        url = f"/transactions/account/{world['sara_current']}"
        assert client.get(url, headers=auth(OMAR)).status_code == 403
        assert client.get(url, headers=auth(NADIA)).status_code == 403

    def test_money_operations_on_someone_elses_account_are_refused_and_change_nothing(
        self, world, api
    ):
        sara_acc, omar_acc = world["sara_current"], world["omar_current"]
        assert api.deposit(OMAR, sara_acc, "1.00").status_code == 403
        assert api.withdraw(OMAR, sara_acc, "1.00").status_code == 403
        assert api.transfer(OMAR, sara_acc, omar_acc, "1.00").status_code == 403
        assert api.balance(SARA, sara_acc) == Decimal("10000.00")
        assert api.balance(OMAR, omar_acc) == 0

    def test_a_manager_without_the_client_cannot_block_or_unblock(self, world, client, auth):
        acc = world["sara_current"]
        assert client.patch(f"/accounts/{acc}/block", headers=auth(NADIA)).status_code == 403
        assert client.patch(f"/accounts/{acc}/unblock", headers=auth(NADIA)).status_code == 403

    def test_admin_can_read_any_account(self, world, client, auth):
        assert client.get(f"/accounts/{world['sara_current']}", headers=auth(ADMIN)).status_code == 200
