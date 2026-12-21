from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer


from app.auth.token_service import TokenService, TokenType
from app.core.config import Settings, get_settings
from app.auth.service import AuthService
from app.auth.service_impl import AuthServiceImpl
from app.users.dependencies import get_user_service
from app.users.service import UserService
from app.auth.exceptions import InvalidTokenError, MissingTokenError, UserBlockedError
from app.core.exceptions import ForbiddenError
from app.users.exceptions import UserNotFoundError
from app.users.models import RoleName, UserStatus
from app.users.schemas import UserRead

# auto_error=False: a missing header raises OUR MissingTokenError (same JSON
# format as every other error). It also adds the "Authorize" button in Swagger.
bearer_scheme = HTTPBearer(auto_error=False, description="Paste the access token")

def get_token_service(settings: Settings = Depends(get_settings)) -> TokenService:
    return TokenService(settings)

def get_auth_service(
    user_service: UserService = Depends(get_user_service),
    token_service: TokenService = Depends(get_token_service),
) -> AuthService:
    return AuthServiceImpl(user_service, token_service)

def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    token_service: TokenService = Depends(get_token_service),
    user_service: UserService = Depends(get_user_service),
)-> UserRead:
    if credentials is None:
        raise MissingTokenError()
    
    payload = token_service.decode(credentials.credentials, TokenType.ACCESS)
    try:
        user = user_service.get_user(int(payload["sub"]))
    except UserNotFoundError:
        raise InvalidTokenError()
    
    if user.status == UserStatus.BLOCKED:
        raise UserBlockedError()
    
    return user

def require_roles(*roles: RoleName):
    def checker(current_user: UserRead = Depends(get_current_user)) -> UserRead:
        if current_user.role not in roles:
            raise ForbiddenError("You do not have permission for this action")
        return current_user
    
    return checker

