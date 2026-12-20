from abc import ABC, abstractmethod
from decimal import Decimal

from app.accounts.schemas import AccountCreate, AccountRead
from app.users.models import User
from app.core.pagination import PaginationParams, Page
from app.transactions.models import Transaction

class AccountService(ABC):
    @abstractmethod
    def create_account(self, actor: User, data: AccountCreate) -> AccountRead: ...
    
    @abstractmethod
    def list_my_accounts(self, user: User, params: PaginationParams) -> Page[AccountRead]: ...
    
    @abstractmethod
    def get_account(self, actor: User, account_id: int) -> AccountRead: ...
    
    @abstractmethod
    def block_account(self, actor: User, account_id: int) -> AccountRead: ...
    
    @abstractmethod
    def unblock_account(self, actor: User, account_id: int) -> AccountRead: ...
    
    @abstractmethod
    def get_account_for_update(self, actor: User, account_id: int) -> AccountRead: ...
    
    @abstractmethod
    def adjust_balance(self, account_id: int, delta: Decimal) -> AccountRead: ...
    
    @abstractmethod
    def get_accounts_for_update(self, actor: User, source_id: int, destination_id: int) -> tuple[AccountRead, AccountRead]: ...
    
    @abstractmethod
    def get_my_account_ids(self, actor: User) -> list[int]: ...
    
    @abstractmethod
    def history_for_account(self, actor: User, account_id: int, params: PaginationParams) -> tuple[list[Transaction], int]:...
    
    @abstractmethod
    def my_history(self, actor: User, params: PaginationParams) -> tuple[list[Transaction], int]: ...