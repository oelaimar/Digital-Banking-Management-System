from abc import ABC, abstractmethod

from app.accounts.schemas import AccountCreate, AccountRead
from app.users.models import User
from app.core.pagination import PaginationParams, Page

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
    