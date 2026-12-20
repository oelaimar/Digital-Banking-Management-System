import secrets
import string
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.pagination import Page, PaginationParams
from app.accounts.exceptions import (
    AccountAlreadyExistsError,
    InvalidAccountOwnerError,
    AccountNotFoundError,
    AccountAccessDeniedError,
    AccountStatusConflictError,    
)
from app.accounts.mapper import to_account_read
from app.accounts.models import Account, AccountStatus
from app.accounts.repository import AccountRepository
from app.accounts.schemas import AccountCreate, AccountRead
from app.accounts.service import AccountService
from app.assignments.exceptions import ClientNotAssignedError
from app.assignments.service import AssignmentService
from app.users.models import RoleName, User, UserStatus
from app.users.service import UserService
from app.audit.service import AuditService
from app.transactions.models import Transaction

class AccountServiceImpl(AccountService):
    def __init__(self, db: Session, repository: AccountRepository, user_service: UserService, assignment_service: AssignmentService, audit_service: AuditService) -> None:
        self._db = db
        self._repository = repository
        self._user_service = user_service
        self._assignment_service = assignment_service
        self._audit = audit_service
        
    def create_account(self, actor: User, data: AccountCreate) -> AccountRead:
        owner = self._user_service.get_user(data.user_id)
        
        if owner.role != RoleName.CLIENT:
            raise InvalidAccountOwnerError("Accounts can only be opened for clients")
         
        if owner.status != UserStatus.ACTIVE:
            raise InvalidAccountOwnerError("The client is blocked")
        
        if actor.role.name == RoleName.MANAGER and not self._assignment_service.is_client_of_manager(actor.id, owner.id):
            raise ClientNotAssignedError()
        
        if self._repository.get_by_user_and_type(owner.id, data.type):
            raise AccountAlreadyExistsError(data.type.value)
        
        account = Account(
            account_number=self._generate_account_number(),
            type=data.type,
            status=AccountStatus.ACTIVE,
            balance=Decimal("0.00"),
            user_id=owner.id,
        )
        try:
            self._repository.add(account)
            self._db.commit()
        except IntegrityError:
            self._db.rollback()
            raise AccountAlreadyExistsError(data.type.value)
        return to_account_read(account)
    
    def _generate_account_number(self) -> str:
        while True:
            number = "FB" + "".join(secrets.choice(string.digits) for _ in range(12))
            if not self._repository.exists_by_number(number):
                return number
            
    def list_my_accounts(self, user: User, params: PaginationParams) -> Page[AccountRead]:
        accounts, total = self._repository.list_by_user(user.id, params)
        return Page.create([to_account_read(a) for a in accounts], total, params)
    
    def get_account(self, actor: User, account_id: int) -> AccountRead:
        account = self._repository.get_by_id(account_id)
        if account is None:
            raise AccountNotFoundError()
        self.ensure_can_access(actor, account)
        return to_account_read(account)
    
    def ensure_can_access(self, actor: User, account: Account) -> None:
        role = actor.role.name
        if role == RoleName.ADMIN:
            return
        if role == RoleName.CLIENT and account.user_id == actor.id:
            return
        if role == RoleName.MANAGER and self._assignment_service.is_client_of_manager(actor.id, account.user_id):
            return
        raise AccountAccessDeniedError()
    
    def block_account(self, actor: User, account_id: int) -> AccountRead: 
        return self._set_status(actor, account_id, AccountStatus.BLOCKED)
    
    def unblock_account(self, actor: User, account_id: int) -> AccountRead:
        return self._set_status(actor, account_id, AccountStatus.ACTIVE)
    
    def _set_status(self, actor: User, account_id: int, new_status: AccountStatus) -> AccountRead:
        account = self._repository.get_by_id(account_id)
        if account is None:
            raise AccountNotFoundError()
        
        self.ensure_can_access(actor, account)
        if account.status == new_status:
            raise AccountStatusConflictError(new_status.value)
        
        account.status = new_status
        self._repository.save(account)
        self._audit.record(actor.id, f"ACCOUNT_{new_status.value}", "account", account.id)
        self._db.commit()
        return to_account_read(account)
    
    def get_account_for_update(self, actor: User, account_id: int) -> AccountRead:
        account = self._repository.get_by_id_for_update(account_id)
        if account is None:
            raise AccountNotFoundError()
        self.ensure_can_access(actor, account)
        return to_account_read(account)

    def adjust_balance(self, account_id: int, delta: Decimal) -> AccountRead:
        
        account = self._repository.get_by_id(account_id)
        account.balance = account.balance + delta
        self._repository.save(account)
        return to_account_read(account)        
    
    def get_accounts_for_update(self, actor: User, source_id: int, destination_id: int) -> tuple[AccountRead, AccountRead]:
        accounts = {a.id: a for a in self._repository.get_many_for_update([source_id, destination_id])}
        source = accounts.get(source_id)
        destination = accounts.get(destination_id)
        if source is None or destination is None:
            raise AccountNotFoundError()
        self.ensure_can_access(actor, source)
        return to_account_read(source), to_account_read(destination)
    
    def get_my_account_ids(self, actor: User) -> list[int]:
        return self._repository.list_ids_by_user(actor.id)
    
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