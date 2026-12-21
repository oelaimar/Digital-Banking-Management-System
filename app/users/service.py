from abc import ABC, abstractmethod

from app.users.schemas import UserCreate, UserRead, UserFilters
from app.users.models import User
from app.core.pagination import Page, PaginationParams

class UserService(ABC):
    @abstractmethod
    def create_user(self, data: UserCreate) -> UserRead: ...
    
    @abstractmethod
    def get_user(self, user_id: int) -> UserRead: ...
    
    @abstractmethod
    def block_user(self, user_id: int, acting_user_id: int) -> UserRead: ...

    @abstractmethod
    def unblock_user(self, user_id: int) -> UserRead: ...
    
    @abstractmethod
    def list_users(self, filters: UserFilters, params: PaginationParams) -> Page[UserRead]: ...
    
    @abstractmethod
    def get_users_by_ids(self, ids: list[int]) -> list[UserRead]: ...
    
    @abstractmethod
    def find_by_email(self, email: str) -> User | None: ...
    
    @abstractmethod
    def find_by_id(self, user_id: int) -> User | None: ...
