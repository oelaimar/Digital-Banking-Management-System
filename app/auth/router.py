from fastapi import APIRouter, Depends

from app.auth.dependencies import get_auth_service
from app.auth.schemas import LoginRequest, TokenPair, RefreshRequest
from app.auth.service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/login", response_model=TokenPair)
def login(data: LoginRequest, service: AuthService = Depends(get_auth_service)):
    return service.login(data)

@router.post("/refresh", response_model=TokenPair)
def refresh(data: RefreshRequest, service: AuthService = Depends(get_auth_service)):
    return service.refresh(data)