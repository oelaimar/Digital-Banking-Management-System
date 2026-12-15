from abc import ABC, abstractmethod

from app.users.schemas import UserCreate, UserRead

class UserService(ABC):
    @abstractmethod
    def create_user(self, data: UserCreate) -> UserRead: ...
    
    @abstractmethod
    def get_user(self, user_id: int) -> UserRead: ...
    