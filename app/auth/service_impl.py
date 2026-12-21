from app.auth.exceptions import InvalidCredentialsError, UserBlockedError, InvalidTokenError
from app.auth.schemas import LoginRequest, TokenPair, RefreshRequest
from app.auth.service import AuthService
from app.auth.token_service import TokenService, TokenType
from app.core.security import verify_password
from app.users.models import User, UserStatus
from app.users.service import UserService

class AuthServiceImpl(AuthService):
    def __init__(self, user_service: UserService, token_service: TokenService):
        self._user_service = user_service
        self._tokens = token_service
        
    def login(self, data: LoginRequest) -> TokenPair:
        user = self._user_service.find_by_email(data.email)
        
        # Same error for an unknown email and a wrong password:
        if user is None or not verify_password(data.password, user.password_hash):
            raise InvalidCredentialsError()
        
        if user.status == UserStatus.BLOCKED:
            raise UserBlockedError()
        
        return self._issue_tokens(user)
    
    def _issue_tokens(self, user: User) -> TokenPair:
        return TokenPair(
            access_token=self._tokens.create_access_token(user.id, user.role.name.value),
            refresh_token=self._tokens.create_refresh_token(user.id),
            expires_in=self._tokens.access_expires_in,
        )
        
    def refresh(self, data: RefreshRequest) -> TokenPair:
        payload = self._tokens.decode(data.refresh_token, TokenType.REFRESH)
        user = self._user_service.find_by_id(int(payload["sub"]))
        if user is None:
            raise InvalidTokenError()
        if user.status == UserStatus.BLOCKED:
            raise UserBlockedError()
        return self._issue_tokens(user)