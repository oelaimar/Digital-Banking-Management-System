from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock, call, patch

import pytest
from sqlalchemy.orm import Session

from app.accounts.models import AccountStatus, AccountType
from app.accounts.service import AccountService
from app.audit.service import AuditService
from app.transactions.exceptions import (
    AccountBlockedError,
    DailyLimitExceededError,
    InsufficientFundsError,
    OperationLimitExceededError,
    SameAccountTransferError,
)
from app.transactions.limits import WITHDRAWAL_LIMITS
from app.transactions.repository import TransactionRepository
from app.transactions.schemas import DepositCreate, TransferCreate, WithdrawalCreate
from app.transactions.service_impl import TransactionServiceImpl

ACTOR = SimpleNamespace(id=3)
CURRENT_PER_OP, CURRENT_PER_DAY = WITHDRAWAL_LIMITS[AccountType.CURRENT]


def make_account(account_id=1, balance="10000.00", status=AccountStatus.ACTIVE,
                 account_type=AccountType.CURRENT):
    return SimpleNamespace(id=account_id, balance=Decimal(balance), status=status,
                           type=account_type)


@pytest.fixture(autouse=True)
def mappers():
    # The mappers are separate code: isolate the service from them.
    with patch("app.transactions.service_impl.to_transaction_read") as tx_read, \
         patch("app.transactions.service_impl.to_transfer_read") as transfer_read:
        yield SimpleNamespace(tx=tx_read, transfer=transfer_read)


@pytest.fixture
def db():
    return Mock(spec=Session)


@pytest.fixture
def repository():
    repo = Mock(spec=TransactionRepository)
    repo.add.return_value = SimpleNamespace(id=10)
    repo.sum_withdrawals_since.return_value = Decimal("0")
    return repo


@pytest.fixture
def accounts():
    return Mock(spec=AccountService)


@pytest.fixture
def audit():
    return Mock(spec=AuditService)


@pytest.fixture
def service(db, repository, accounts, audit):
    return TransactionServiceImpl(db, repository, accounts, audit)


def assert_rolled_back(db):
    db.rollback.assert_called_once()
    db.commit.assert_not_called()


# ---------------------------------------------------------------- deposit
class TestDeposit:
    DATA = DepositCreate(account_id=1, amount=Decimal("100.00"))

    def test_success_updates_balance_audits_and_commits(
        self, service, db, repository, accounts, audit, mappers
    ):
        accounts.get_account_for_update.return_value = make_account()
        updated = SimpleNamespace(balance=Decimal("10100.00"))
        accounts.adjust_balance.return_value = updated

        result = service.deposit(ACTOR, self.DATA)

        accounts.get_account_for_update.assert_called_once_with(ACTOR, 1)
        accounts.adjust_balance.assert_called_once_with(1, Decimal("100.00"))
        assert audit.record.call_args.args[:4] == (3, "DEPOSIT", "transaction", 10)
        db.commit.assert_called_once()
        db.rollback.assert_not_called()
        mappers.tx.assert_called_once_with(repository.add.return_value, updated)
        assert result is mappers.tx.return_value

    @pytest.mark.parametrize("status", [s for s in AccountStatus if s != AccountStatus.ACTIVE])
    def test_inactive_account_is_refused_before_any_write(
        self, status, service, db, repository, accounts
    ):
        accounts.get_account_for_update.return_value = make_account(status=status)

        with pytest.raises(AccountBlockedError):
            service.deposit(ACTOR, self.DATA)

        repository.add.assert_not_called()
        accounts.adjust_balance.assert_not_called()
        assert_rolled_back(db)

    def test_access_check_failure_stops_everything(self, service, db, repository, accounts):
        accounts.get_account_for_update.side_effect = PermissionError("not your account")

        with pytest.raises(PermissionError):
            service.deposit(ACTOR, self.DATA)

        repository.add.assert_not_called()
        assert_rolled_back(db)

    def test_any_failure_after_the_write_rolls_back_everything(
        self, service, db, accounts, audit
    ):
        accounts.get_account_for_update.return_value = make_account()
        audit.record.side_effect = RuntimeError("audit table is down")

        with pytest.raises(RuntimeError):
            service.deposit(ACTOR, self.DATA)

        assert_rolled_back(db)  # balance change and transaction row are not committed


# ------------------------------------------------------------- withdrawal
def withdrawal(amount):
    return WithdrawalCreate(account_id=1, amount=Decimal(amount))


class TestWithdraw:
    def test_success(self, service, db, repository, accounts, audit, mappers):
        accounts.get_account_for_update.return_value = make_account()
        updated = SimpleNamespace(balance=Decimal("9900.00"))
        accounts.adjust_balance.return_value = updated

        result = service.withdraw(ACTOR, withdrawal("100.00"))

        accounts.adjust_balance.assert_called_once_with(1, Decimal("-100.00"))
        assert audit.record.call_args.args[:4] == (3, "WITHDRAWAL", "transaction", 10)
        db.commit.assert_called_once()
        mappers.tx.assert_called_once_with(repository.add.return_value, updated)
        assert result is mappers.tx.return_value

    @pytest.mark.parametrize("account_type", list(AccountType))
    def test_amount_over_the_per_operation_limit_is_refused(
        self, account_type, service, db, repository, accounts
    ):
        per_operation, _ = WITHDRAWAL_LIMITS[account_type]
        accounts.get_account_for_update.return_value = make_account(account_type=account_type)

        with pytest.raises(OperationLimitExceededError):
            service.withdraw(ACTOR, withdrawal(str(per_operation + 1)))

        repository.sum_withdrawals_since.assert_not_called()  # cheap check first
        repository.add.assert_not_called()
        assert_rolled_back(db)

    def test_amount_exactly_at_the_per_operation_limit_is_allowed(
        self, service, db, accounts
    ):
        accounts.get_account_for_update.return_value = make_account()

        service.withdraw(ACTOR, withdrawal(str(CURRENT_PER_OP)))

        db.commit.assert_called_once()

    def test_daily_limit_exceeded(self, service, db, repository, accounts):
        accounts.get_account_for_update.return_value = make_account()
        repository.sum_withdrawals_since.return_value = Decimal(CURRENT_PER_DAY - 50)

        with pytest.raises(DailyLimitExceededError):
            service.withdraw(ACTOR, withdrawal("100.00"))

        repository.add.assert_not_called()
        assert_rolled_back(db)

    def test_reaching_exactly_the_daily_limit_is_allowed(
        self, service, db, repository, accounts
    ):
        accounts.get_account_for_update.return_value = make_account()
        repository.sum_withdrawals_since.return_value = Decimal(CURRENT_PER_DAY - 100)

        service.withdraw(ACTOR, withdrawal("100.00"))

        db.commit.assert_called_once()

    def test_the_daily_window_starts_at_midnight_utc(self, service, repository, accounts):
        accounts.get_account_for_update.return_value = make_account()

        service.withdraw(ACTOR, withdrawal("10.00"))

        account_id, since = repository.sum_withdrawals_since.call_args.args
        assert account_id == 1
        assert (since.hour, since.minute, since.second) == (0, 0, 0)
        assert since.utcoffset().total_seconds() == 0

    def test_insufficient_funds(self, service, db, repository, accounts):
        accounts.get_account_for_update.return_value = make_account(balance="50.00")

        with pytest.raises(InsufficientFundsError):
            service.withdraw(ACTOR, withdrawal("100.00"))

        repository.add.assert_not_called()
        accounts.adjust_balance.assert_not_called()
        assert_rolled_back(db)

    def test_blocked_account(self, service, db, repository, accounts):
        accounts.get_account_for_update.return_value = make_account(status=AccountStatus.BLOCKED)

        with pytest.raises(AccountBlockedError):
            service.withdraw(ACTOR, withdrawal("10.00"))

        repository.sum_withdrawals_since.assert_not_called()
        assert_rolled_back(db)


# --------------------------------------------------------------- transfer
def transfer_data(amount="100.00", source=1, destination=2):
    return TransferCreate(source_account_id=source, destination_account_id=destination,
                          amount=Decimal(amount))


class TestTransfer:
    def test_same_account_is_refused_before_touching_anything(
        self, service, db, accounts
    ):
        with pytest.raises(SameAccountTransferError):
            service.transfer(ACTOR, transfer_data(source=1, destination=1))

        accounts.get_accounts_for_update.assert_not_called()
        db.commit.assert_not_called()

    def test_success_moves_money_both_ways_in_one_commit(
        self, service, db, repository, accounts, audit, mappers
    ):
        accounts.get_accounts_for_update.return_value = (make_account(1), make_account(2))
        updated_source = SimpleNamespace(balance=Decimal("9900.00"))
        accounts.adjust_balance.side_effect = [updated_source, SimpleNamespace()]

        result = service.transfer(ACTOR, transfer_data())

        assert accounts.adjust_balance.call_args_list == [
            call(1, Decimal("-100.00")), call(2, Decimal("100.00"))
        ]
        assert audit.record.call_args.args[:4] == (3, "TRANSFER", "transaction", 10)
        db.commit.assert_called_once()
        mappers.transfer.assert_called_once_with(repository.add.return_value, updated_source)
        assert result is mappers.transfer.return_value

    def test_insufficient_funds_moves_nothing(self, service, db, repository, accounts):
        accounts.get_accounts_for_update.return_value = (
            make_account(1, balance="50.00"), make_account(2),
        )

        with pytest.raises(InsufficientFundsError):
            service.transfer(ACTOR, transfer_data("100.00"))

        accounts.adjust_balance.assert_not_called()
        repository.add.assert_not_called()
        assert_rolled_back(db)

    @pytest.mark.parametrize("blocked", ["source", "destination"])
    def test_a_blocked_account_on_either_side_is_refused(
        self, blocked, service, db, accounts
    ):
        source = make_account(1, status=AccountStatus.BLOCKED if blocked == "source" else AccountStatus.ACTIVE)
        destination = make_account(2, status=AccountStatus.BLOCKED if blocked == "destination" else AccountStatus.ACTIVE)
        accounts.get_accounts_for_update.return_value = (source, destination)

        with pytest.raises(AccountBlockedError):
            service.transfer(ACTOR, transfer_data())

        accounts.adjust_balance.assert_not_called()
        assert_rolled_back(db)

    def test_failure_on_the_second_balance_update_rolls_back_the_first(
        self, service, db, accounts
    ):
        accounts.get_accounts_for_update.return_value = (make_account(1), make_account(2))
        accounts.adjust_balance.side_effect = [SimpleNamespace(), RuntimeError("db error")]

        with pytest.raises(RuntimeError):
            service.transfer(ACTOR, transfer_data())

        assert_rolled_back(db)  # atomicity: money is never debited without being credited


# ---------------------------------------------------------------- history
class TestHistory:
    PARAMS = Mock()

    def test_account_history_checks_access_then_reads(self, service, repository, accounts):
        accounts.get_account.return_value = make_account(5)
        repository.list_by_accounts.return_value = (["tx"], 1)

        result = service.history_for_account(ACTOR, 5, self.PARAMS)

        accounts.get_account.assert_called_once_with(ACTOR, 5)
        repository.list_by_accounts.assert_called_once_with([5], self.PARAMS)
        assert result == (["tx"], 1)

    def test_history_is_never_read_when_the_access_check_fails(
        self, service, repository, accounts
    ):
        accounts.get_account.side_effect = PermissionError("not your account")

        with pytest.raises(PermissionError):
            service.history_for_account(ACTOR, 5, self.PARAMS)

        repository.list_by_accounts.assert_not_called()  # no data leak (IDOR)

    def test_my_history_covers_all_my_accounts(self, service, repository, accounts):
        accounts.get_my_account_ids.return_value = [1, 2]
        repository.list_by_accounts.return_value = ([], 0)

        service.my_history(ACTOR, self.PARAMS)

        repository.list_by_accounts.assert_called_once_with([1, 2], self.PARAMS)
