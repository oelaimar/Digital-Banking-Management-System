from abc import ABC, abstractmethod

from app.auth.schemas import LoginRequest, TokenPair

class AuthService(ABC):
    @abstractmethod
    def login(self, data: LoginRequest) -> TokenPair: ...
    