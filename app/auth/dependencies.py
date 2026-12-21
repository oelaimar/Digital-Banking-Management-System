from fastapi import Depends

from app.auth.token_service import TokenService
from app.core.config import Settings, get_settings
from app.auth.service import AuthService
from app.auth.service_impl import AuthServiceImpl
from app.users.dependencies import get_user_service
from app.users.service import UserService

def get_token_service(settings: Settings = Depends(get_settings)) -> TokenService:
    return TokenService(settings)

def get_auth_service(
    user_service: UserService = Depends(get_user_service),
    token_service: TokenService = Depends(get_token_service),
) -> AuthService:
    return AuthServiceImpl(user_service, token_service)

