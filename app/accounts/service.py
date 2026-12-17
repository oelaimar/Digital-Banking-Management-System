from abc import ABC, abstractmethod

from app.accounts.schemas import AccountCreate, AccountRead
from app.users.models import User

class AccountService(ABC):
    @abstractmethod
    def create_account(self, actor: User, data: AccountCreate) -> AccountRead: ...