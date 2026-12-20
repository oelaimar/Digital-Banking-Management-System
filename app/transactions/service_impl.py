from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.accounts.models import AccountStatus
from app.accounts.schemas import AccountRead
from app.accounts.service import AccountService
from app.transactions.exceptions import (
    AccountBlockedError,
    DailyLimitExceededError,
    InsufficientFundsError,
    OperationLimitExceededError,
    SameAccountTransferError,
)
from app.transactions.limits import WITHDRAWAL_LIMITS
from app.transactions.mapper import to_transaction_read, to_transfer_read
from app.transactions.models import Deposit, Withdrawal, Transfer, Transaction
from app.transactions.repository import TransactionRepository
from app.transactions.schemas import DepositCreate, TransactionRead, WithdrawalCreate, TransferRead, TransferCreate
from app.transactions.service import TransactionService
from app.users.models import User
from app.audit.service import AuditService
from app.core.pagination import PaginationParams

class TransactionServiceImpl(TransactionService):
    def __init__(
        self, db: Session, repository: TransactionRepository, account_service: AccountService,audit_service: AuditService
    ) -> None:
        self._db = db
        self._repository = repository
        self._account_service = account_service
        self._audit = audit_service
        
    def deposit(self, actor: User, data: DepositCreate) -> TransactionRead:
        try:
            account = self._account_service.get_account_for_update(actor, data.account_id)
            self._ensure_active(account)
            tx = self._repository.add(
                Deposit(account_id=account.id, amount=data.amount, reason=data.reason)
            )
            updated = self._account_service.adjust_balance(account.id, data.amount)
            self._audit.record(actor.id, "DEPOSIT", "transaction", tx.id, f"account={data.account_id} amount={data.amount}")
            self._db.commit()
        except Exception:
            self._db.rollback()
            raise
        return to_transaction_read(tx, updated)
    
    def withdraw(self, actor: User, data: WithdrawalCreate) -> TransactionRead:
        try:
            account = self._account_service.get_account_for_update(actor, data.account_id)
            self._ensure_active(account)

            per_operation, per_day = WITHDRAWAL_LIMITS[account.type]
            if data.amount > per_operation:
                raise OperationLimitExceededError(per_operation)

            spent = self._repository.sum_withdrawals_since(account.id, self._start_of_day())
            if spent + data.amount > per_day:
                raise DailyLimitExceededError(per_day, spent)

            if account.balance < data.amount:
                raise InsufficientFundsError()

            tx = self._repository.add(
                Withdrawal(account_id=account.id, amount=data.amount, reason=data.reason)
            )
            updated = self._account_service.adjust_balance(account.id, -data.amount)
            self._audit.record(actor.id, "WITHDRAWAL", "transaction", tx.id, f"account={data.account_id} amount={data.amount}")
            self._db.commit()
        except Exception:
            self._db.rollback()
            raise
        return to_transaction_read(tx, updated)
    
    @staticmethod
    def _ensure_active(account: AccountRead) -> None:
        if account.status != AccountStatus.ACTIVE:
            raise AccountBlockedError()
        
    @staticmethod
    def _start_of_day() -> datetime:
        return datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    
    def transfer(self, actor: User, data: TransferCreate) -> TransferRead:
        if data.source_account_id == data.destination_account_id:
            raise SameAccountTransferError()
        try:
            source, destination = self._account_service.get_accounts_for_update(
                actor, data.source_account_id, data.destination_account_id
            )
            self._ensure_active(source)
            self._ensure_active(destination)
            if source.balance < data.amount:
                raise InsufficientFundsError()
            
            tx = self._repository.add(
                Transfer(
                    source_account_id=source.id,
                    destination_account_id=destination.id,
                    amount=data.amount,
                    reason=data.reason,
                )
            )
            updated_source = self._account_service.adjust_balance(source.id, -data.amount)
            self._account_service.adjust_balance(destination.id, data.amount)
            self._audit.record(actor.id, "TRANSFER", "transaction", tx.id, f"from={data.source_account_id} to={data.destination_account_id} amount={data.amount}")
            self._db.commit()
        except Exception:
            self._db.rollback()
            raise
        return to_transfer_read(tx, updated_source)
    
    def history_for_account(
        self, actor: User, account_id: int, params: PaginationParams
    ) -> tuple[list[Transaction], int]:
        account = self._account_service.get_account(actor, account_id)
        return self._repository.list_by_accounts([account.id], params)

    def my_history(
        self, actor: User, params: PaginationParams
    ) -> tuple[list[Transaction], int]:
        ids = self._account_service.get_my_account_ids(actor)
        return self._repository.list_by_accounts(ids, params)
    