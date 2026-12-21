from abc import ABC, abstractmethod

from app.auth.schemas import LoginRequest, RefreshRequest, TokenPair

class AuthService(ABC):
    @abstractmethod
    def login(self, data: LoginRequest) -> TokenPair: ...
    
    @abstractmethod
    def refresh(self, data: RefreshRequest) -> TokenPair: ...