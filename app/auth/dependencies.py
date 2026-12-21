from fastapi import Depends

from app.auth.token_service import TokenService
from app.core.config import Settings, get_settings

def get_token_service(settings: Settings = Depends(get_settings)) -> TokenService:
    return TokenService(settings)